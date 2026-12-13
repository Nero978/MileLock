"""Index finalized registry, escrow, change order and dispute logs."""

import argparse
import json
import logging
import time
from dataclasses import dataclass
from uuid import uuid4

from eth_abi import decode
from eth_utils import keccak, to_checksum_address
from fastapi import HTTPException
from sqlalchemy import delete, insert, select, update
from sqlalchemy.exc import IntegrityError, OperationalError

from app.core.config import get_settings
from app.db.session import get_engine
from app.models import index_cursors, project_events
from app.models.timeline import fund_entries
from app.routes.content.terms import read
from app.utils import chain
from app.utils.chain import rpc_call

log = logging.getLogger(__name__)
LEASE_SECONDS = 120
RPC_INTERVAL = 0.15
LOGS_PER_CHECKPOINT = 20
UINT = "uint256"
PROJECT = ("project_id", UINT)
MILESTONE = ("milestone_id", UINT)
PROPOSAL = ("proposal_id", UINT)
ACTOR = ("actor", "address")
DIGEST = ("digest", "bytes32")
FREELANCER_SHARE = ("freelancer_share", UINT)


@dataclass(frozen=True)
class Event:
    contract: str
    name: str
    indexed: tuple
    data: tuple = ()

    @property
    def topic(self):
        types = ",".join(kind for _, kind in self.indexed + self.data)
        return "0x" + keccak(text=f"{self.name}({types})").hex()

    def decode(self, entry):
        values = []
        for word, (_, kind) in zip(entry["topics"][1:], self.indexed, strict=True):
            values.extend(decode([kind], bytes.fromhex(word[2:])))
        values.extend(decode([kind for _, kind in self.data], bytes.fromhex(entry["data"][2:])))
        return {
            name: "0x" + value.hex() if isinstance(value, bytes) else value
            for (name, _), value in zip(self.indexed + self.data, values, strict=True)
        }


EVENTS = {
    event.topic: event
    for event in (
        Event("registry", "ProjectCreated", (PROJECT, ACTOR, ("freelancer", "address"))),
        Event("registry", "ProjectAccepted", (PROJECT,)),
        Event("registry", "TermsRecorded", (MILESTONE,), (("version", "uint64"),)),
        Event("escrow", "Withdrawal", (ACTOR,), (("amount", UINT),)),
        Event("escrow", "Funded", (MILESTONE,), (("amount", UINT),)),
        Event("escrow", "Delivered", (MILESTONE,), (DIGEST,)),
        Event("escrow", "ReworkRequested", (MILESTONE,)),
        Event("escrow", "Settled", (MILESTONE,), (("client_share", UINT), FREELANCER_SHARE)),
        Event("changes", "Proposed", (PROPOSAL, MILESTONE)),
        Event("changes", "ApprovalSet", (PROPOSAL, ACTOR), (("approved", "bool"),)),
        Event("changes", "Applied", (PROPOSAL,)),
        Event("disputes", "DisputeOpened", (MILESTONE, ACTOR)),
        Event("disputes", "EvidenceSubmitted", (MILESTONE, ACTOR), (DIGEST,)),
        Event("disputes", "RulingIssued", (MILESTONE,), (FREELANCER_SHARE,)),
    )
}


class EventIndexer:
    def __init__(self, engine, settings, registry):
        self.has_more = False
        self.log_limit = None
        self.next_request = 0.0
        self.engine = engine
        self.settings = settings
        self.registry = to_checksum_address(registry)
        self.scope = {"chain_id": settings.chain_id, "registry": self.registry}

    def request(self, operation, *args):
        # All index reads share one provider budget, including contract lookups.
        for attempt in range(4):
            delay = self.next_request - time.monotonic()
            if delay > 0:
                time.sleep(delay)
            self.next_request = time.monotonic() + RPC_INTERVAL
            try:
                return operation(*args, self.settings)
            except chain.TransientRPCError:
                if attempt == 3:
                    raise
                time.sleep(2**attempt)

    def rpc(self, method, params):
        result = self.request(rpc_call, method, params)
        if result is None:
            raise HTTPException(503, f"Missing RPC result for {method}")
        return result

    def contracts(self):
        def address(owner, getter):
            (value,) = self.request(read, owner, getter + "()", [], ["address"])
            return to_checksum_address(value)

        changes = address(self.registry, "changeOrders")
        escrow = address(changes, "escrow")
        disputes = address(escrow, "disputeResolution")
        if address(escrow, "registry") != self.registry or address(disputes, "escrow") != escrow:
            raise ValueError("The contracts do not belong to this registry")
        return {
            "registry": self.registry,
            "changes": changes,
            "escrow": escrow,
            "disputes": disputes,
        }

    def cursor(self, start_block):
        query = select(index_cursors).filter_by(**self.scope)
        try:
            with self.engine.begin() as connection:
                row = connection.execute(query).mappings().first()
                if row is None:
                    connection.execute(
                        insert(index_cursors).values(
                            **self.scope,
                            start_block=start_block,
                            next_block=start_block,
                            generation=str(uuid4()),
                        )
                    )
                    row = connection.execute(query).mappings().one()
        except IntegrityError:
            # Another worker initialized the same cursor before our insert.
            with self.engine.connect() as connection:
                row = connection.execute(query).mappings().one()
        if row["start_block"] != start_block:
            raise ValueError(
                "Start block differs from the saved cursor. Use --rebuild to change it."
            )
        return row

    def rebuild(self, start_block):
        with self.engine.begin() as connection:
            connection.execute(delete(index_cursors).filter_by(**self.scope))
            connection.execute(delete(fund_entries).filter_by(**self.scope))
            connection.execute(delete(project_events).filter_by(**self.scope))
            connection.execute(
                insert(index_cursors).values(
                    **self.scope,
                    start_block=start_block,
                    next_block=start_block,
                    generation=str(uuid4()),
                )
            )

    def logs(self, filters, start, end):
        while start <= end:
            stop = min(end, start + self.log_limit - 1) if self.log_limit else end
            query = {**filters, "fromBlock": hex(start), "toBlock": hex(stop)}
            entries = self.rpc("eth_getLogs", [query])
            if not isinstance(entries, list):
                raise ValueError("Invalid log response")
            for entry in entries:
                if not start <= int(entry["blockNumber"], 16) <= stop:
                    raise ValueError("RPC returned a log outside the requested range")
                yield entry
            start = stop + 1

    def collect(self, contracts, start, end, *, timeline_start):
        # During backfill the sender and unrelated project history are already indexed.
        topics = [
            topic
            for topic, event in EVENTS.items()
            if end >= timeline_start or event.name in ("Withdrawal", "Settled", "RulingIssued")
        ]
        entries = self.logs({"address": list(contracts.values()), "topics": [topics]}, start, end)
        points, senders, milestones, proposals, rows = {}, {}, {}, {}, {}
        for entry in entries:
            if entry.get("removed"):
                raise ValueError("RPC returned a removed log for a finalized block")
            event = EVENTS[entry["topics"][0]]
            block_no = int(entry["blockNumber"], 16)
            if block_no < timeline_start and event.name not in (
                "Withdrawal",
                "Settled",
                "RulingIssued",
            ):
                continue
            if entry["address"].lower() != contracts[event.contract].lower():
                continue
            fields = event.decode(entry)
            project_id = fields.pop("project_id", None)
            milestone_id = fields.pop("milestone_id", None)
            proposal_id = fields.pop("proposal_id", None)
            if proposal_id is not None:
                if milestone_id is not None:
                    proposals[proposal_id] = milestone_id
                elif proposal_id not in proposals:
                    proposals[proposal_id] = self.request(
                        read,
                        contracts["changes"],
                        "proposals(uint256)",
                        [proposal_id],
                        [UINT, UINT, "uint64", "uint64", "bytes32", "bool", "bool", "bool"],
                    )[0]
                milestone_id = proposals[proposal_id]
            if project_id is None and event.name != "Withdrawal":
                if milestone_id not in milestones:
                    milestones[milestone_id] = self.request(
                        read,
                        self.registry,
                        "getTerms(uint256)",
                        [milestone_id],
                        [UINT, UINT, "uint64", "uint64", "bytes32"],
                    )[0]
                project_id = milestones[milestone_id]
            if not project_id and event.name != "Withdrawal":
                raise ValueError("RPC returned an event without a project")
            tx = entry["transactionHash"].lower()
            actor = fields.pop("actor", None)
            if actor is None and block_no >= timeline_start:
                if tx not in senders:
                    transaction = self.rpc("eth_getTransactionByHash", [tx])
                    if not transaction.get("from"):
                        raise HTTPException(503, "Missing transaction sender")
                    senders[tx] = transaction["from"]
                actor = senders[tx]
            block_hash = entry["blockHash"]
            if block_hash not in points:
                block = self.rpc("eth_getBlockByHash", [block_hash, False])
                if not block.get("number") or not block.get("timestamp"):
                    raise HTTPException(503, "Incomplete block")
                if int(block["number"], 16) != block_no or not start <= block_no <= end:
                    raise ValueError("RPC returned a block outside the requested log range")
                points[block_hash] = int(block["timestamp"], 16)
            index = int(entry["logIndex"], 16)
            rows[tx, index] = {
                **self.scope,
                "tx_hash": tx,
                "log_index": index,
                "project_id": str(project_id) if project_id is not None else None,
                "milestone_id": str(milestone_id) if milestone_id is not None else None,
                "proposal_id": str(proposal_id) if proposal_id is not None else None,
                "kind": event.name,
                "actor": to_checksum_address(actor) if actor else None,
                "block_number": block_no,
                "block_time": points[block_hash],
                "details_json": json.dumps(
                    {
                        key: str(value) if type(value) is int else value
                        for key, value in fields.items()
                    }
                ),
            }
        return list(rows.values())

    def ledger(self, rows):
        # All logs of one transaction are in the same block, even for wallet batches.
        rulings = {(r["tx_hash"], r["milestone_id"]) for r in rows if r["kind"] == "RulingIssued"}
        projects = {}
        for row in rows:
            if row["kind"] not in ("Withdrawal", "Settled"):
                continue
            fields = json.loads(row["details_json"])
            base = {
                k: v
                for k, v in row.items()
                if k not in ("actor", "details_json", "proposal_id", "kind")
            }
            if row["kind"] == "Withdrawal":
                yield dict(base, account=row["actor"], kind="withdrawal", amount=fields["amount"])
                continue
            pid = row["project_id"]
            if pid not in projects:
                projects[pid] = self.request(chain.read_project_roles, self.registry, int(pid))
            ruled = (row["tx_hash"], row["milestone_id"]) in rulings
            for role, kind in (
                ("client", "refund"),
                ("freelancer", "award" if ruled else "approval"),
            ):
                amount = fields[role + "_share"]
                if int(amount):
                    yield dict(base, account=projects[pid][role], kind=kind, amount=amount)

    def sync_batch(self, start_block, batch_size, *, generation=None):
        if int(self.rpc("eth_chainId", []), 16) != self.settings.chain_id:
            raise ValueError("RPC network does not match CHAIN_ID")
        cursor = self.cursor(start_block)
        if generation is not None and cursor["generation"] != generation:
            return False
        # Pre-upgrade cursors replay only the missing ledger, preserving timeline rows.
        funds_start = cursor["funds_next_block"]
        start = start_block if funds_start is None else funds_start
        finalized = self.rpc("eth_getBlockByNumber", ["finalized", False])
        if not finalized.get("number"):
            raise HTTPException(503, "Missing finalized block number")
        tip = int(finalized["number"], 16)
        end = min(start + batch_size - 1, tip)
        self.has_more = end < tip
        if end < start:
            return False
        contracts = self.contracts()
        # Limit the work lost on interruption without committing every small RPC page.
        while start <= end:
            stop = end
            if self.log_limit:
                stop = min(end, start + self.log_limit * LOGS_PER_CHECKPOINT - 1)
            try:
                rows = self.collect(contracts, start, stop, timeline_start=cursor["next_block"])
            except chain.LogRangeLimit as exc:
                if exc.blocks >= (self.log_limit or stop - start + 1):
                    raise
                self.log_limit = exc.blocks
                continue
            if not self.commit_batch(cursor, stop, rows, renew=generation is not None):
                return False
            start = stop + 1
            cursor = {
                **cursor,
                "next_block": max(cursor["next_block"], start),
                "funds_next_block": start,
            }
        return True

    def commit_batch(self, cursor, end, rows, *, renew):
        entries = list(self.ledger(rows))
        rows = [
            r
            for r in rows
            if r["kind"] != "Withdrawal" and r["block_number"] >= cursor["next_block"]
        ]
        progress = {"next_block": max(cursor["next_block"], end + 1), "funds_next_block": end + 1}
        # A throttled batch can take longer than one lease. Renew atomically with
        # each checkpoint, only for the background worker that owns this generation.
        if renew:
            progress["lease_until"] = int(time.time()) + LEASE_SECONDS
        with self.engine.begin() as connection:
            result = connection.execute(
                update(index_cursors)
                .filter_by(
                    **self.scope,
                    next_block=cursor["next_block"],
                    funds_next_block=cursor["funds_next_block"],
                    generation=cursor["generation"],
                )
                .values(**progress)
            )
            # The events and next block commit together. A racing worker or rebuild
            # invalidates this batch before any event is written.
            if result.rowcount == 1 and entries:
                connection.execute(insert(fund_entries), entries)
            if result.rowcount == 1 and rows:
                connection.execute(insert(project_events), rows)
        return result.rowcount == 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", required=True)
    parser.add_argument("--start-block", required=True, type=int)
    parser.add_argument("--batch-size", type=int, default=250)
    parser.add_argument("--follow", action="store_true")
    parser.add_argument("--rebuild", action="store_true")
    args = parser.parse_args()
    if args.start_block < 0 or not 1 <= args.batch_size <= 2000:
        parser.error("Start block must be nonnegative and batch size must be between 1 and 2000")
    logging.basicConfig(level=logging.INFO)
    indexer = EventIndexer(get_engine(), get_settings(), args.registry)
    if args.rebuild:
        if int(indexer.rpc("eth_chainId", []), 16) != indexer.settings.chain_id:
            parser.error("RPC network does not match CHAIN_ID")
        indexer.contracts()
        indexer.rebuild(args.start_block)
    while True:
        try:
            if indexer.sync_batch(args.start_block, args.batch_size):
                continue
        except (HTTPException, OperationalError) as exc:
            if not args.follow:
                raise
            log.warning(
                "Index sync failed (%s); retrying from the saved cursor", type(exc).__name__
            )
        if not args.follow:
            return
        time.sleep(12)


if __name__ == "__main__":
    main()
