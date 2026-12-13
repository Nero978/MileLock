import json
import time
from contextlib import contextmanager

from eth_utils import to_checksum_address
from fastapi import HTTPException
from sqlalchemy import func, insert, select, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.core.config import get_settings
from app.db.session import get_engine
from app.models import activity_bindings, content_versions, term_bindings, users
from app.routes.content.activity import verify_activity
from app.routes.content.terms import verify_terms
from app.schemas.content import (
    BoundActivity,
    BoundTerms,
    ContentConfirmRequest,
    ContentDraftRequest,
    ContentHashOnlyRequest,
    ContentHashResponse,
    ContentPayload,
    ContentVersion,
)
from app.utils.chain import assert_successful_receipt, fetch_receipt, require_participant
from app.utils.content_hash import canonical_fields, content_hash, require_nonempty_hash_input
from app.utils.jwt_session import SessionClaims


@contextmanager
def db_connection():
    try:
        engine = get_engine()
        with engine.begin() as connection:
            yield connection
    except (ValueError, SQLAlchemyError):
        raise HTTPException(status_code=503, detail="Content database unavailable") from None


def wallet_for(claims: SessionClaims) -> str:
    with db_connection() as connection:
        address = connection.scalar(
            select(users.c.wallet_address).where(users.c.id == claims.user_id)
        )
    if not address:
        raise HTTPException(status_code=401, detail="Authentication required")
    return to_checksum_address(address)


def row_version(row) -> ContentVersion:
    payload = json.loads(row["payload_json"]) if row["payload_json"] else None
    return ContentVersion(
        id=int(row["id"]),
        kind=row["kind"],
        chain_id=int(row["chain_id"]),
        contract_address=row["contract_address"],
        subject_key=row["subject_key"],
        version_no=int(row["version_no"]),
        status=row["status"],
        payload=payload,
        content_hash=row["content_hash"],
        tx_hash=row["tx_hash"],
        created_by=row["created_by"],
        created_at=int(row["created_at"]),
        confirmed_at=int(row["confirmed_at"]) if row["confirmed_at"] is not None else None,
    )


def next_version_no(connection, kind: str, chain_id: int, contract: str, subject_key: str) -> int:
    current = connection.scalar(
        select(func.max(content_versions.c.version_no)).where(
            content_versions.c.kind == kind,
            content_versions.c.chain_id == chain_id,
            content_versions.c.contract_address == contract,
            content_versions.c.subject_key == subject_key,
        )
    )
    return int(current or 0) + 1


def hash_payload(payload: ContentPayload) -> ContentHashResponse:
    values = require_nonempty_hash_input(payload.kind, payload.fields)
    return ContentHashResponse(
        kind=payload.kind,
        content_hash=content_hash(payload.kind, payload.fields),
        values=values,
    )


def create_draft(claims: SessionClaims, payload: ContentDraftRequest) -> ContentVersion:
    settings = get_settings()
    if payload.chain_id != settings.chain_id:
        raise HTTPException(status_code=400, detail="Unexpected chain id")
    wallet = wallet_for(claims)
    contract = to_checksum_address(payload.contract_address)
    fields = canonical_fields(payload.kind, payload.fields)
    digest = content_hash(payload.kind, fields)
    require_nonempty_hash_input(payload.kind, fields)
    now = int(time.time())
    with db_connection() as connection:
        version_no = next_version_no(
            connection, payload.kind, payload.chain_id, contract, payload.subject_key
        )
        result = connection.execute(
            insert(content_versions).values(
                kind=payload.kind,
                chain_id=payload.chain_id,
                contract_address=contract,
                subject_key=payload.subject_key,
                version_no=version_no,
                status="draft",
                payload_json=json.dumps(fields, ensure_ascii=False, separators=(",", ":")),
                content_hash=digest,
                tx_hash=None,
                created_by=wallet,
                created_at=now,
                confirmed_at=None,
            )
        )
        row = (
            connection.execute(
                select(content_versions).where(
                    content_versions.c.id == result.inserted_primary_key[0]
                )
            )
            .mappings()
            .one()
        )
    return row_version(row)


def confirm_version(
    claims: SessionClaims,
    version_id: int | None,
    payload: ContentConfirmRequest,
    *,
    recovery_hash: str | None = None,
) -> ContentVersion:
    settings = get_settings()
    wallet = wallet_for(claims)
    contract = to_checksum_address(payload.contract_address)
    if payload.terms and payload.activity:
        raise HTTPException(400, "Specify one binding context")
    if payload.chain_id != settings.chain_id:
        raise HTTPException(status_code=400, detail="Unexpected chain id")

    with db_connection() as connection:
        if version_id is None:
            if not payload.terms or not recovery_hash:
                raise HTTPException(400, "Missing recovery context")
            columns = content_versions.c
            kind = (
                "milestone_terms"
                if contract == to_checksum_address(payload.terms.registry)
                else "change_order"
            )
            candidates = (
                select(columns.id)
                .where(
                    columns.created_by == wallet,
                    columns.chain_id == payload.chain_id,
                    columns.contract_address == contract,
                    columns.kind == kind,
                    columns.content_hash == recovery_hash,
                )
                .with_for_update()
            )
            version_id = connection.scalar(
                candidates.where(columns.tx_hash == payload.tx_hash.lower())
            )
            if version_id is None:
                matches = connection.scalars(
                    candidates.where(columns.status == "draft").limit(2)
                ).all()
                if len(matches) != 1:
                    raise HTTPException(409, "No unique matching draft")
                version_id = matches[0]
        row = (
            connection.execute(
                select(content_versions)
                .where(content_versions.c.id == version_id)
                .with_for_update()
            )
            .mappings()
            .one_or_none()
        )
        if row is None:
            raise HTTPException(status_code=404, detail="Content version not found")
        if row["status"] == "confirmed":
            if (
                payload.activity
                and row["created_by"] == wallet
                and row["contract_address"] == contract
            ):
                b = activity_bindings.c
                ctx = payload.activity
                if (
                    connection.scalar(
                        select(b.content_id).where(
                            b.content_id == version_id,
                            b.chain_id == payload.chain_id,
                            b.tx == payload.tx_hash.lower(),
                            b.registry == to_checksum_address(ctx.registry),
                            b.project_id == str(ctx.project_id),
                            b.milestone_id == str(ctx.milestone_id),
                        )
                    )
                    is not None
                ):
                    return row_version(row)
            # A successful commit can outlive the HTTP response. Only replay the
            # same author's exact binding, without publishing another version.
            if (
                payload.terms
                and row["created_by"] == wallet
                and row["tx_hash"] == payload.tx_hash.lower()
                and row["contract_address"] == contract
                and connection.scalar(
                    select(term_bindings.c.content_id).where(
                        term_bindings.c.content_id == version_id,
                        term_bindings.c.chain_id == payload.chain_id,
                        term_bindings.c.registry == to_checksum_address(payload.terms.registry),
                        term_bindings.c.project_id == str(payload.terms.project_id),
                    )
                )
                is not None
            ):
                return row_version(row)
            raise HTTPException(status_code=409, detail="Content version already confirmed")
        if row["status"] != "draft":
            raise HTTPException(status_code=400, detail="Only draft versions can be confirmed")
        if to_checksum_address(row["created_by"]) != wallet:
            raise HTTPException(status_code=403, detail="Only the draft author may confirm it")
        if int(row["chain_id"]) != payload.chain_id:
            raise HTTPException(status_code=400, detail="Chain id does not match the draft")
        if to_checksum_address(row["contract_address"]) != contract:
            raise HTTPException(status_code=400, detail="Contract address does not match the draft")

        stored = json.loads(row["payload_json"] or "{}")
        expected = content_hash(row["kind"], stored)
        if expected.lower() != row["content_hash"].lower():
            raise HTTPException(status_code=409, detail="Stored payload no longer matches its hash")

        receipt = fetch_receipt(payload.tx_hash, settings)
        assert_successful_receipt(
            receipt,
            chain_id=payload.chain_id,
            contract_address=contract,
            content_hash=row["content_hash"],
            settings=settings,
        )

        if payload.activity:
            if row["kind"] != "approval" and not stored.get("summary", "").strip():
                raise HTTPException(422, "Description required")
            try:
                binding = verify_activity(row, payload, receipt, wallet, stored, settings)
                connection.execute(insert(activity_bindings).values(**binding))
            except (KeyError, TypeError, ValueError, IntegrityError) as exc:
                raise HTTPException(409, "Invalid or duplicate milestone action") from exc
        if payload.terms:
            try:
                binding = verify_terms(row, payload, receipt, wallet, settings)
            except (KeyError, ValueError, TypeError, IndexError) as exc:
                raise HTTPException(409, "Invalid terms transaction") from exc
            try:
                connection.execute(insert(term_bindings).values(**binding))
            except IntegrityError as exc:
                raise HTTPException(409, "Terms already recorded") from exc

        duplicate = connection.scalar(
            select(content_versions.c.id).where(
                content_versions.c.tx_hash == payload.tx_hash.lower(),
                content_versions.c.id != version_id,
            )
        )
        if duplicate is not None and not payload.activity:
            raise HTTPException(
                status_code=409, detail="Transaction already confirms another version"
            )

        now = int(time.time())
        updated = connection.execute(
            update(content_versions)
            .where(
                content_versions.c.id == version_id,
                content_versions.c.status == "draft",
            )
            .values(
                status="confirmed",
                tx_hash=payload.tx_hash.lower(),
                confirmed_at=now,
            )
        )
        if updated.rowcount != 1:
            raise HTTPException(status_code=409, detail="Content version already confirmed")
        row = (
            connection.execute(select(content_versions).where(content_versions.c.id == version_id))
            .mappings()
            .one()
        )
    return row_version(row)


def register_hash_only(claims: SessionClaims, payload: ContentHashOnlyRequest) -> ContentVersion:
    """Record an on-chain hash with no off-chain payload so existing milestones still display."""
    settings = get_settings()
    if payload.chain_id != settings.chain_id:
        raise HTTPException(status_code=400, detail="Unexpected chain id")
    wallet = wallet_for(claims)
    contract = to_checksum_address(payload.contract_address)
    now = int(time.time())
    with db_connection() as connection:
        version_no = next_version_no(
            connection, payload.kind, payload.chain_id, contract, payload.subject_key
        )
        result = connection.execute(
            insert(content_versions).values(
                kind=payload.kind,
                chain_id=payload.chain_id,
                contract_address=contract,
                subject_key=payload.subject_key,
                version_no=version_no,
                status="confirmed",
                payload_json=None,
                content_hash=payload.content_hash.lower(),
                tx_hash=payload.tx_hash.lower() if payload.tx_hash else None,
                created_by=wallet,
                created_at=now,
                confirmed_at=now,
            )
        )
        row = (
            connection.execute(
                select(content_versions).where(
                    content_versions.c.id == result.inserted_primary_key[0]
                )
            )
            .mappings()
            .one()
        )
    return row_version(row)


def list_versions(
    claims: SessionClaims,
    *,
    kind: str,
    chain_id: int,
    contract_address: str,
    subject_key: str,
) -> list[ContentVersion]:
    wallet = wallet_for(claims)
    contract = to_checksum_address(contract_address)
    with db_connection() as connection:
        rows = (
            connection.execute(
                select(content_versions)
                .where(
                    # Shared terms are read via list_terms after a project role check.
                    content_versions.c.created_by == wallet,
                    content_versions.c.kind == kind,
                    content_versions.c.chain_id == chain_id,
                    content_versions.c.contract_address == contract,
                    content_versions.c.subject_key == subject_key,
                )
                .order_by(content_versions.c.version_no.asc())
            )
            .mappings()
            .all()
        )
    return [row_version(row) for row in rows]


def update_draft(claims: SessionClaims, version_id: int, payload: ContentPayload) -> ContentVersion:
    wallet = wallet_for(claims)
    fields = canonical_fields(payload.kind, payload.fields)
    digest = content_hash(payload.kind, fields)
    require_nonempty_hash_input(payload.kind, fields)
    with db_connection() as connection:
        row = (
            connection.execute(
                select(content_versions)
                .where(content_versions.c.id == version_id)
                .with_for_update()
            )
            .mappings()
            .one_or_none()
        )
        if row is None:
            raise HTTPException(status_code=404, detail="Content version not found")
        if row["status"] != "draft":
            raise HTTPException(
                status_code=409, detail="Confirmed content can only be corrected by a new version"
            )
        if to_checksum_address(row["created_by"]) != wallet:
            raise HTTPException(status_code=403, detail="Only the draft author may edit it")
        if row["kind"] != payload.kind:
            raise HTTPException(status_code=400, detail="Content kind cannot change")
        connection.execute(
            update(content_versions)
            .where(content_versions.c.id == version_id)
            .values(
                payload_json=json.dumps(fields, ensure_ascii=False, separators=(",", ":")),
                content_hash=digest,
            )
        )
        row = (
            connection.execute(select(content_versions).where(content_versions.c.id == version_id))
            .mappings()
            .one()
        )
    return row_version(row)


def list_terms(claims, chain_id, registry, project_id, milestone_id):
    settings = get_settings()
    if chain_id != settings.chain_id:
        raise HTTPException(400, "Unexpected chain id")
    registry = to_checksum_address(registry)
    require_participant(registry, project_id, wallet_for(claims), settings)
    b = term_bindings.c
    query = (
        select(content_versions, b.milestone_id, b.proposal_id, b.base_version, b.amount, b.due_at)
        .join(term_bindings)
        .where(
            b.chain_id == chain_id,
            b.registry == registry,
            b.project_id == str(project_id),
            b.milestone_id == str(milestone_id),
            content_versions.c.status == "confirmed",
        )
    )
    with db_connection() as connection:
        rows = connection.execute(query).mappings().all()
    return [BoundTerms(content=row_version(row), **row) for row in rows]


def list_activity(claims, chain_id, registry, project_id, milestone_id):
    settings = get_settings()
    if chain_id != settings.chain_id:
        raise HTTPException(400, "Unexpected chain id")
    registry = to_checksum_address(registry)
    require_participant(registry, project_id, wallet_for(claims), settings)
    b = activity_bindings.c
    query = (
        select(content_versions, b.chain_digest, b.client_share, b.freelancer_share)
        .join(activity_bindings)
        .where(
            b.chain_id == chain_id,
            b.registry == registry,
            b.project_id == str(project_id),
            b.milestone_id == str(milestone_id),
            content_versions.c.status == "confirmed",
        )
        .order_by(b.block_no, b.tx_index)
    )
    with db_connection() as connection:
        rows = connection.execute(query).mappings().all()
    return [BoundActivity(content=row_version(row), **row) for row in rows]
