"""Finalized account entries. Live withdrawable balances remain on chain."""

from typing import Annotated, Literal

from eth_utils import to_checksum_address
from fastapi import APIRouter, BackgroundTasks, Depends, Query, Response
from sqlalchemy import and_, or_, select

from app.core.config import get_settings
from app.models.timeline import fund_entries, index_cursors
from app.routes.auth.dependencies import require_access_claims
from app.routes.content.service import db_connection, wallet_for
from app.timeline_sync import refresh_status
from app.utils.jwt_session import SessionClaims

router = APIRouter(prefix="/funds", tags=["funds"])


@router.get("/{view}")
def funds(
    view: Literal["summary", "transactions", "withdrawals"],
    registry: Annotated[str, Query(pattern=r"^0x[0-9a-fA-F]{40}$")],
    response: Response,
    tasks: BackgroundTasks,
    claims: Annotated[SessionClaims, Depends(require_access_claims)],
    kind: Literal["approval", "award", "refund", "withdrawal"] | None = None,
    project_id: Annotated[int | None, Query(gt=0, lt=2**256)] = None,
    since: Annotated[int | None, Query(ge=0, lt=2**63)] = None,
    until: Annotated[int | None, Query(ge=0, lt=2**63)] = None,
    before: Annotated[str | None, Query(pattern=r"^[0-9]{1,18}:[0-9]{1,9}$")] = None,
    limit: Annotated[int, Query(ge=1, le=50)] = 12,
    refresh: bool = True,
):
    response.headers["Cache-Control"] = "no-store"
    settings = get_settings()
    account = wallet_for(claims)
    registry = to_checksum_address(registry)
    scope = dict(chain_id=settings.chain_id, registry=registry)
    e = fund_entries.c
    query = select(fund_entries).filter_by(**scope, account=account)
    with db_connection() as conn:
        engine = conn.engine
        cursor = conn.execute(select(index_cursors).filter_by(**scope)).mappings().first()
        result = {"account": account}
        if view == "summary":
            # SQL decimal sums can truncate uint256 values. Sum exact wei in Python.
            incoming = withdrawn = 0
            for category, amount in conn.execute(query.with_only_columns(e.kind, e.amount)):
                if category == "withdrawal":
                    withdrawn += int(amount)
                else:
                    incoming += int(amount)
            result.update(incoming=str(incoming), withdrawn=str(withdrawn))
        else:
            if view == "withdrawals":
                kind = "withdrawal"
            if kind:
                query = query.where(e.kind == kind)
            if project_id is not None:
                query = query.where(e.project_id == str(project_id))
            if since is not None:
                query = query.where(e.block_time >= since)
            if until is not None:
                query = query.where(e.block_time < until)
            if before:
                block, index = map(int, before.split(":"))
                query = query.where(
                    or_(e.block_number < block, and_(e.block_number == block, e.log_index < index))
                )
            rows = (
                conn.execute(
                    query.order_by(e.block_number.desc(), e.log_index.desc()).limit(limit + 1)
                )
                .mappings()
                .all()
            )
            page = rows[:limit]
            result.update(
                items=[dict(row) for row in page],
                next_cursor=f"{page[-1]['block_number']}:{page[-1]['log_index']}"
                if len(rows) > limit
                else None,
            )
    state, retry = refresh_status(engine, settings, registry, cursor, tasks if refresh else None)
    position = cursor and cursor["funds_next_block"]
    return {
        **result,
        "sync_state": state,
        "retry_in": retry,
        "indexed_through": position - 1 if position else None,
    }
