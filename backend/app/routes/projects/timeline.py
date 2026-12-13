"""Read project events and attach only verified, authorized originals."""

import json

from eth_utils import to_checksum_address
from fastapi import HTTPException
from sqlalchemy import and_, or_, select

from app.core.config import get_settings
from app.models import (
    activity_bindings,
    content_versions,
    index_cursors,
    project_events,
    term_bindings,
)
from app.routes.content.service import db_connection, wallet_for
from app.timeline_sync import refresh_status
from app.utils.chain import require_participant
from app.utils.content_hash import content_hash

ACTIVITY_KIND = {
    "Delivered": "delivery",
    "ReworkRequested": "rework",
    "EvidenceSubmitted": "evidence",
    "RulingIssued": "ruling",
}


def originals(connection, scope, rows):
    c = content_versions.c
    txs = [row["tx_hash"] for row in rows if row["kind"] in ACTIVITY_KIND]
    terms_txs = [row["tx_hash"] for row in rows if row["kind"] == "TermsRecorded"]
    proposals = {row["proposal_id"] for row in rows if row["kind"] in ("Proposed", "Applied")}
    activity, terms, changes = {}, {}, {}
    if txs:
        b = activity_bindings.c
        bound = connection.execute(
            select(c.kind, c.payload_json, c.content_hash, b.tx, b.milestone_id, b.chain_digest)
            .join(activity_bindings)
            .where(
                b.chain_id == scope["chain_id"],
                b.registry == scope["registry"],
                b.project_id == scope["project_id"],
                b.tx.in_(txs),
                c.status == "confirmed",
            )
        ).mappings()
        activity = {(row["tx"], row["milestone_id"]): row for row in bound}
    if terms_txs or proposals:
        b = term_bindings.c
        bound = connection.execute(
            select(c.kind, c.payload_json, c.content_hash, c.tx_hash, b.milestone_id, b.proposal_id)
            .join(term_bindings)
            .where(
                b.chain_id == scope["chain_id"],
                b.registry == scope["registry"],
                b.project_id == scope["project_id"],
                or_(
                    and_(b.proposal_id == "0", c.tx_hash.in_(terms_txs)),
                    b.proposal_id.in_(proposals),
                ),
                c.status == "confirmed",
            )
        ).mappings()
        for row in bound:
            if row["proposal_id"] == "0":
                terms[row["tx_hash"], row["milestone_id"]] = row
            else:
                changes[row["proposal_id"], row["milestone_id"]] = row
    return activity, terms, changes


def original_for(row, details, bound):
    activity, terms, changes = bound
    event = row["kind"]
    key = (row["tx_hash"], row["milestone_id"])
    if event in ACTIVITY_KIND:
        expected = ACTIVITY_KIND[event]
        original = activity.get(key)
        if original and event in ("Delivered", "EvidenceSubmitted"):
            if not details.get("digest") == original["chain_digest"] == original["content_hash"]:
                return None
    elif event == "TermsRecorded":
        expected = "milestone_terms"
        original = terms.get(key)
    elif event in ("Proposed", "Applied"):
        expected = "change_order"
        original = changes.get((row["proposal_id"], row["milestone_id"]))
        if event == "Proposed" and original and original["tx_hash"] != row["tx_hash"]:
            return None
    else:
        return None

    if original is None or original["kind"] != expected or not original["payload_json"]:
        return None
    try:
        fields = json.loads(original["payload_json"])
        if content_hash(expected, fields) != original["content_hash"]:
            return None
        if event == "RulingIssued" and fields.get("share") != details.get("freelancer_share"):
            return None
    except (ValueError, AttributeError, TypeError):
        return None
    return {"kind": expected, "fields": fields}


def get_timeline(claims, chain_id, registry, project_id, before, limit, tasks=None):
    settings = get_settings()
    if chain_id != settings.chain_id:
        raise HTTPException(400, "Unexpected chain id")
    registry = to_checksum_address(registry)
    require_participant(registry, project_id, wallet_for(claims), settings)
    scope = {"chain_id": chain_id, "registry": registry, "project_id": str(project_id)}
    e = project_events.c
    query = select(project_events).filter_by(**scope)
    if before:
        block, index = map(int, before.split(":"))
        query = query.where(
            or_(e.block_number < block, and_(e.block_number == block, e.log_index < index))
        )
    with db_connection() as connection:
        rows = (
            connection.execute(
                query.order_by(e.block_number.desc(), e.log_index.desc()).limit(limit + 1)
            )
            .mappings()
            .all()
        )
        page = rows[:limit]
        bound = originals(connection, scope, page)
        cursor = (
            connection.execute(
                select(index_cursors).where(
                    index_cursors.c.chain_id == chain_id, index_cursors.c.registry == registry
                )
            )
            .mappings()
            .first()
        )

        engine = connection.engine

    state, retry_in = refresh_status(engine, settings, registry, cursor, tasks)
    items = []
    for row in page:
        event = dict(row)
        details = json.loads(event.pop("details_json"))
        event["details"] = details
        event["content"] = original_for(row, details, bound)
        items.append(event)
    return {
        "items": items,
        "sync_state": state,
        "retry_in": retry_in,
        "next_cursor": f"{page[-1]['block_number']}:{page[-1]['log_index']}"
        if len(rows) > limit
        else None,
        "indexed_through": cursor["next_block"] - 1
        if cursor and cursor["next_block"] > cursor["start_block"]
        else None,
    }
