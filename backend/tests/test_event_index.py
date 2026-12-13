import json
import os
import secrets
import unittest
from unittest.mock import patch

from eth_abi import encode
from eth_utils import to_checksum_address
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, insert, select, update
from sqlalchemy.pool import StaticPool

from app.core.config import Settings
from app.db.base import metadata
from app.db.session import get_engine
from app.index_events import EVENTS, EventIndexer
from app.main import app
from app.models import activity_bindings, content_versions, project_events
from app.routes.auth.dependencies import require_access_claims
from app.utils.content_hash import content_hash


def address():
    return to_checksum_address("0x" + secrets.token_hex(20))


class EventIndexTest(unittest.TestCase):
    def setUp(self):
        if os.getenv("MILELOCK_TEST_MYSQL") == "1":
            self.engine = get_engine()
        else:
            self.engine = create_engine(
                "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
            )
            metadata.create_all(self.engine)
            self.addCleanup(self.engine.dispose)
        self.settings = Settings()
        self.chain_id = self.settings.chain_id
        self.registry, self.escrow, self.changes, self.disputes = [address() for _ in range(4)]
        self.client_wallet, self.freelancer, self.arbitrator = [address() for _ in range(3)]
        self.actor = self.client_wallet
        self.contracts = {
            "registry": self.registry,
            "escrow": self.escrow,
            "changes": self.changes,
            "disputes": self.disputes,
        }
        self.project = 9
        self.milestone = 70
        self.proposal = 81
        self.finalized = 12
        self.entries = []
        self.scans = []
        self.fail = False
        self.enterContext(patch("app.index_events.rpc_call", side_effect=self.rpc))
        self.enterContext(patch("app.index_events.read", side_effect=self.read))
        self.enterContext(patch("app.routes.content.service.get_engine", return_value=self.engine))
        self.enterContext(
            patch("app.routes.projects.timeline.get_settings", return_value=self.settings)
        )
        self.enterContext(
            patch("app.routes.projects.timeline.wallet_for", side_effect=lambda _: self.actor)
        )
        self.enterContext(
            patch(
                "app.utils.chain.read_project_roles",
                return_value={
                    "client": self.client_wallet,
                    "freelancer": self.freelancer,
                    "arbitrator": self.arbitrator,
                },
            )
        )
        self.enterContext(
            patch.dict(app.dependency_overrides, {require_access_claims: lambda: None})
        )
        self.api = self.enterContext(TestClient(app))

    def read(self, contract, method, args, outputs, settings):
        if method == "getTerms(uint256)":
            return (self.project if args[0] == self.milestone else self.project + 1,)
        if method == "proposals(uint256)":
            self.assertEqual(args, [self.proposal])
            return (self.milestone,)
        return (
            {
                "changeOrders()": self.changes,
                "escrow()": self.escrow,
                "disputeResolution()": self.disputes,
                "registry()": self.registry,
            }[method],
        )

    def rpc(self, method, params, settings):
        if method == "eth_chainId":
            return hex(self.chain_id)
        if method == "eth_getBlockByNumber":
            self.assertEqual(params, ["finalized", False])
            return {"number": hex(self.finalized)}
        if method == "eth_getLogs":
            start, end = (int(params[0][key], 16) for key in ("fromBlock", "toBlock"))
            self.scans.append((start, end))
            if self.fail:
                raise HTTPException(503, "RPC failed")
            return [row for row in self.entries if start <= int(row["blockNumber"], 16) <= end]
        if method == "eth_getBlockByHash":
            block = int(params[0], 16)
            return {"number": hex(block), "timestamp": hex(1700000000 + block)}
        if method == "eth_getTransactionByHash":
            return {"from": self.client_wallet}
        raise AssertionError(method)

    def emit(self, name, block, slot, indexed, data=(), tx=None):
        event = next(item for item in EVENTS.values() if item.name == name)
        tx = tx or "0x" + secrets.token_hex(32)
        self.entries.append(
            {
                "address": self.contracts[event.contract],
                "transactionHash": tx,
                "blockHash": f"0x{block:064x}",
                "blockNumber": hex(block),
                "logIndex": hex(slot),
                "topics": [
                    event.topic,
                    *[
                        "0x" + encode([kind], [value]).hex()
                        for (_, kind), value in zip(event.indexed, indexed, strict=True)
                    ],
                ],
                "data": "0x" + encode([kind for _, kind in event.data], data).hex(),
            }
        )
        return tx

    def indexer(self):
        return EventIndexer(self.engine, self.settings, self.registry)

    def fetch_rows(self):
        with self.engine.connect() as connection:
            return (
                connection.execute(
                    select(project_events)
                    .where(project_events.c.registry == self.registry)
                    .order_by(project_events.c.block_number, project_events.c.log_index)
                )
                .mappings()
                .all()
            )

    def test_restart_duplicate_logs_and_rebuild_produce_identical_index(self):
        self.emit("ProjectCreated", 10, 0, [self.project, self.client_wallet, self.freelancer])
        self.emit("TermsRecorded", 10, 1, [self.milestone], [1])
        tx = self.emit("Proposed", 11, 0, [self.proposal, self.milestone])
        self.emit("ApprovalSet", 11, 1, [self.proposal, self.client_wallet], [True], tx=tx)
        self.entries.append(self.entries[-1])
        self.emit("Applied", 12, 0, [self.proposal])
        self.emit("ReworkRequested", 13, 0, [self.milestone])

        self.assertTrue(self.indexer().sync_batch(10, 2))
        self.fail = True
        with self.assertRaises(HTTPException):
            self.indexer().sync_batch(10, 2)
        self.assertEqual(self.indexer().cursor(10)["next_block"], 12)
        self.fail = False
        self.assertTrue(self.indexer().sync_batch(10, 2))
        self.assertFalse(self.indexer().sync_batch(10, 2))
        original = self.fetch_rows()
        self.assertEqual(
            [row["kind"] for row in original],
            ["ProjectCreated", "TermsRecorded", "Proposed", "ApprovalSet", "Applied"],
        )
        self.assertEqual(original[-1]["project_id"], str(self.project))
        self.assertEqual(original[-1]["milestone_id"], str(self.milestone))
        self.assertEqual(original[3]["actor"], self.client_wallet)
        self.assertEqual(original[-1]["block_time"], 1700000012)
        self.assertEqual(self.scans, [(10, 11), (12, 12), (12, 12)])
        indexer = self.indexer()
        indexer.rebuild(10)
        while indexer.sync_batch(10, 1):
            pass
        self.assertEqual(self.fetch_rows(), original)

    def test_pages_expose_verified_original_only_to_project_participants(self):
        fields = {"summary": "Evidence", "links": "https://example.org/proof"}
        digest = content_hash("evidence", fields)
        tx = self.emit("DisputeOpened", 10, 0, [self.milestone, self.freelancer])
        self.emit(
            "EvidenceSubmitted",
            10,
            1,
            [self.milestone, self.freelancer],
            [bytes.fromhex(digest[2:])],
            tx=tx,
        )
        self.emit("RulingIssued", 11, 0, [self.milestone], [75])
        self.emit("Settled", 11, 1, [self.milestone], [25, 75])
        self.emit("Settled", 12, 0, [self.milestone + 1], [100, 0])
        self.indexer().sync_batch(10, 10)

        with self.engine.begin() as connection:
            result = connection.execute(
                insert(content_versions).values(
                    kind="evidence",
                    chain_id=self.chain_id,
                    contract_address=self.disputes,
                    subject_key=tx,
                    version_no=1,
                    status="confirmed",
                    payload_json=json.dumps(fields),
                    content_hash=digest,
                    created_by=self.freelancer,
                    created_at=0,
                    tx_hash=tx,
                )
            )
            content_id = result.inserted_primary_key[0]
            connection.execute(
                insert(activity_bindings).values(
                    content_id=content_id,
                    chain_id=self.chain_id,
                    registry=self.registry,
                    project_id=str(self.project),
                    milestone_id=str(self.milestone),
                    tx=tx,
                    block_no=10,
                    tx_index=1,
                    chain_digest=digest,
                )
            )
        url = f"/api/projects/{self.chain_id}/{self.registry}/{self.project}/timeline"
        for wallet in (self.client_wallet, self.freelancer, self.arbitrator):
            self.actor = wallet
            response = self.api.get(url, params={"limit": 2})
            self.assertEqual(response.status_code, 200, response.text)
            self.assertEqual(response.headers["cache-control"], "no-store")
            first = response.json()
            self.assertEqual(first["indexed_through"], 12)
            self.assertEqual([row["kind"] for row in first["items"]], ["Settled", "RulingIssued"])
            self.assertEqual(first["items"][0]["details"]["freelancer_share"], "75")
            second = self.api.get(url, params={"before": first["next_cursor"]}).json()
            self.assertIsNone(second["next_cursor"])
            self.assertEqual(
                [row["kind"] for row in second["items"]], ["EvidenceSubmitted", "DisputeOpened"]
            )
            self.assertEqual(second["items"][0]["content"]["fields"], fields)
            self.assertIsNone(second["items"][1]["content"])

        with self.engine.begin() as connection:
            connection.execute(
                update(content_versions)
                .where(content_versions.c.id == content_id)
                .values(payload_json=json.dumps({"summary": "Tampered"}))
            )
        self.assertIsNone(self.api.get(url).json()["items"][2]["content"])
        self.actor = address()
        self.assertEqual(self.api.get(url).status_code, 403)


if __name__ == "__main__":
    unittest.main()
