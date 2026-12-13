"""Bounded, request-triggered timeline refresh shared by all API workers."""

import logging
import time
from uuid import uuid4

from sqlalchemy import update
from sqlalchemy.exc import SQLAlchemyError

from app.index_events import EventIndexer
from app.models import index_cursors

log = logging.getLogger(__name__)
LEASE_SECONDS = 120
COOLDOWN_SECONDS = 30
MAX_BATCHES = 3
BATCH_SIZE = 1000


def refresh_status(engine, settings, registry, cursor, tasks):
    """A saved cursor or a server-side deployment entry authorizes the scan."""
    try:
        return _claim_refresh(engine, settings, registry, cursor, tasks)
    except SQLAlchemyError as exc:
        # Scheduling is best effort. A failed lease write must not discard a readable page.
        log.warning("Cannot schedule timeline refresh (%s)", type(exc).__name__)
        return "failed", COOLDOWN_SECONDS


def _claim_refresh(engine, settings, registry, cursor, tasks):
    indexer = EventIndexer(engine, settings, registry)
    if cursor is None:
        start = settings.timeline_start_blocks.get(registry)
        if start is None:
            return "unconfigured", 0
        if tasks is None:
            return "idle", 0
        cursor = indexer.cursor(start)
    now = int(time.time())
    if cursor["lease_until"] > now:
        return "running", 0
    if tasks is None or cursor["retry_after"] > now:
        state = cursor["sync_state"]
        if state == "running":  # A stopped worker left an expired lease.
            state = "failed"
        return state, max(0, cursor["retry_after"] - now)

    # Compare-and-swap across processes. No connection is held while waiting on RPC.
    token = str(uuid4())
    c = index_cursors.c
    with engine.begin() as connection:
        claimed = connection.execute(
            update(index_cursors)
            .filter_by(**indexer.scope, generation=cursor["generation"])
            .where(c.lease_until <= now, c.retry_after <= now)
            .values(generation=token, lease_until=now + LEASE_SECONDS, sync_state="running")
        )
    if claimed.rowcount == 1:
        tasks.add_task(run_refresh, indexer, cursor["start_block"], token)
    # A racing request won the lease, or a rebuild invalidated this snapshot.
    # In either case ask the client to re-read without triggering another job.
    return "running", 0


def run_refresh(indexer, start_block, token):
    state = "failed"
    try:
        for _ in range(MAX_BATCHES):
            if (
                not indexer.sync_batch(start_block, BATCH_SIZE, generation=token)
                or not indexer.has_more
            ):
                state = "idle"
                break
            # Renew only our own lease. Rebuilds and replacement jobs fence out old writes.
            with indexer.engine.begin() as connection:
                renewed = connection.execute(
                    update(index_cursors)
                    .filter_by(**indexer.scope, generation=token)
                    .values(lease_until=int(time.time()) + LEASE_SECONDS)
                )
            if not renewed.rowcount:
                return
        else:
            state = "partial"
    except Exception as exc:
        # The response was already sent. Keep the last committed batch for the next visit.
        log.warning("Timeline refresh interrupted (%s)", type(exc).__name__)
    try:
        with indexer.engine.begin() as connection:
            connection.execute(
                update(index_cursors)
                .filter_by(**indexer.scope, generation=token)
                .values(
                    sync_state=state, lease_until=0, retry_after=int(time.time()) + COOLDOWN_SECONDS
                )
            )
    except SQLAlchemyError:
        log.warning("Timeline refresh lease will expire automatically")
