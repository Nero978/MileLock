import json
import os
import secrets
import unittest
from unittest.mock import patch

from eth_abi import encode
from eth_utils import to_checksum_address
from fastapi import BackgroundTasks, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, insert, select, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.pool import StaticPool

from app.core.config import Settings
from app.db.base import metadata
from app.db.session import get_engine
from app.index_events import EVENTS, EventIndexer
from app.main import app
from app.models import activity_bindings, content_versions, project_events
from app.routes.auth.dependencies import require_access_claims
from app.timeline_sync import refresh_status, run_refresh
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
        self.enterContext(patch("app.index_events.RPC_INTERVAL", 0))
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

    @property
    def url(self):
        return f"/api/projects/{self.chain_id}/{self.registry}/{self.project}/timeline"

    def test_authorized_first_page_serves_snapshot_then_refreshes_once(self):
        self.settings.timeline_start_blocks = {self.registry: 10}
        self.emit("ProjectAccepted", 10, 0, [self.project])
        self.actor = address()
        self.assertEqual(self.api.get(self.url).status_code, 403)
        self.actor = self.client_wallet
        self.api.get(self.url, params={"before": "12:0"})
        self.api.get(self.url, params={"refresh": False})
        self.assertEqual(self.scans, [])
        first = self.api.get(self.url).json()
        self.assertEqual((first["items"], first["sync_state"]), ([], "running"))
        self.assertEqual(self.scans, [(10, 12)])
        latest = self.api.get(self.url).json()
        self.assertEqual(latest["items"][0]["kind"], "ProjectAccepted")
        self.assertEqual(latest["sync_state"], "idle")
        self.assertGreater(latest["retry_in"], 0)
        self.finalized = 15
        self.api.get(self.url.replace("/9/", "/10/"))
        self.assertEqual(self.scans, [(10, 12)])

    def test_failed_schedule_still_returns_cached_timeline(self):
        self.emit("ProjectAccepted", 10, 0, [self.project])
        self.indexer().sync_batch(10, 3)
        with (
            patch("app.timeline_sync._claim_refresh", side_effect=SQLAlchemyError()),
            self.assertLogs("app.timeline_sync"),
        ):
            response = self.api.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["sync_state"], "failed")
        self.assertEqual(response.json()["items"][0]["kind"], "ProjectAccepted")

    def test_unknown_registry_cannot_start_scan(self):
        self.assertEqual(self.api.get(self.url).json()["sync_state"], "unconfigured")
        self.assertEqual(self.scans, [])

    def test_lease_is_exclusive_and_expired_worker_cannot_write(self):
        indexer = self.indexer()
        cursor = indexer.cursor(10)
        tasks = BackgroundTasks()
        with patch("app.timeline_sync.time.time", return_value=1000):
            for _ in range(2):
                refresh_status(self.engine, self.settings, self.registry, cursor, tasks)
        self.assertEqual(len(tasks.tasks), 1)
        old = indexer.cursor(10)
        with patch("app.timeline_sync.time.time", return_value=1121):
            refresh_status(self.engine, self.settings, self.registry, old, tasks)
        self.assertEqual(len(tasks.tasks), 2)
        run_refresh(indexer, 10, old["generation"])
        self.assertEqual(self.scans, [])
        self.assertEqual(indexer.cursor(10)["sync_state"], "running")
        run_refresh(indexer, 10, indexer.cursor(10)["generation"])
        self.assertEqual(self.scans, [(10, 12)])

    def test_bounded_catchup_resumes_on_next_request(self):
        self.indexer().cursor(10)
        self.finalized = 3011
        with patch("app.timeline_sync.time.time", return_value=1000):
            self.api.get(self.url)
            page = self.api.get(self.url, params={"refresh": False}).json()
        self.assertEqual((page["indexed_through"], page["sync_state"]), (3009, "partial"))
        with patch("app.timeline_sync.time.time", return_value=1031):
            self.api.get(self.url)
        self.assertEqual(self.scans[-1], (3010, 3011))
        self.assertEqual(self.indexer().cursor(10)["sync_state"], "idle")

    def test_split_log_ranges_checkpoint_and_resume(self):
        from app.utils.chain import LogRangeLimit, TransientRPCError

        self.finalized = 233
        self.emit("Withdrawal", 209, 0, [self.actor], [100])
        self.emit("Withdrawal", 210, 0, [self.actor], [200])
        self.emit("ProjectAccepted", 233, 0, [self.project])
        indexer = self.indexer()
        calls = []
        interrupted = True

        def rpc(method, params, settings):
            if method == "eth_getLogs":
                start, end = (int(params[0][key], 16) for key in ("fromBlock", "toBlock"))
                calls.append((start, end))
                if end - start + 1 > 10:
                    raise LogRangeLimit(10)
                if interrupted and start == 220:
                    raise TransientRPCError()
            return self.rpc(method, params, settings)

        with (
            patch("app.index_events.rpc_call", side_effect=rpc),
            patch("app.index_events.time.sleep") as sleep,
        ):
            with self.assertRaises(TransientRPCError):
                indexer.sync_batch(10, 1000)
            self.assertEqual(calls[0], (10, 233))
            self.assertEqual(calls[1:21], [(n, n + 9) for n in range(10, 210, 10)])
            self.assertEqual(calls[-4:], [(220, 229)] * 4)
            self.assertEqual([c.args[0] for c in sleep.call_args_list if c.args[0] >= 1], [1, 2, 4])
            self.assertEqual(indexer.cursor(10)["funds_next_block"], 210)
            self.assertEqual(self.funds("summary")["withdrawn"], "100")
            interrupted = False
            calls.clear()
            self.assertTrue(indexer.sync_batch(10, 1000))
            self.assertEqual(calls, [(210, 219), (220, 229), (230, 233)])
            self.assertFalse(indexer.sync_batch(10, 1000))
            self.assertEqual(self.funds("summary")["withdrawn"], "300")
            self.assertEqual(self.fetch_rows()[0]["block_number"], 233)

    def test_contract_lookup_retries_and_background_checkpoint_renews_lease(self):
        from app.utils.chain import TransientRPCError

        indexer = self.indexer()
        cursor = indexer.cursor(10)
        attempts = 0

        def lookup(*args):
            nonlocal attempts
            attempts += 1
            if attempts == 1:
                raise TransientRPCError()
            return self.read(*args)

        with (
            patch("app.index_events.read", side_effect=lookup),
            patch("app.index_events.time.sleep") as sleep,
            patch("app.index_events.time.time", return_value=1000),
        ):
            self.assertTrue(indexer.sync_batch(10, 1, generation=cursor["generation"]))
            self.assertEqual(indexer.cursor(10)["lease_until"], 1120)
            sleep.assert_called_once_with(1)
            self.assertTrue(indexer.sync_batch(10, 1))
            self.assertEqual(indexer.cursor(10)["lease_until"], 1120)

    def test_transient_log_error_retries_same_page(self):
        from app.utils.chain import TransientRPCError

        indexer = self.indexer()
        with (
            patch("app.index_events.rpc_call", side_effect=[TransientRPCError(), [], []]) as rpc,
            patch("app.index_events.RPC_INTERVAL", 0.1),
            patch("app.index_events.time.monotonic", return_value=0),
            patch("app.index_events.time.sleep") as sleep,
        ):
            indexer.log_limit = 10
            self.assertEqual(list(indexer.logs({}, 1, 11)), [])
            self.assertEqual(rpc.call_args_list[0], rpc.call_args_list[1])
            self.assertEqual(
                rpc.call_args_list[2].args[1], [{"fromBlock": "0xb", "toBlock": "0xb"}]
            )
            self.assertEqual(sleep.call_args_list[0].args, (1,))
            self.assertTrue(any(0 < c.args[0] <= 0.1 for c in sleep.call_args_list))

    def test_missing_rpc_data_preserves_cache_and_retries_same_block(self):
        self.emit("ProjectAccepted", 10, 0, [self.project])
        self.emit("ProjectAccepted", 11, 0, [self.project])
        indexer = self.indexer()
        indexer.sync_batch(10, 1)
        for method in (
            "eth_getTransactionByHash",
            "eth_getBlockByHash",
            "eth_getBlockByNumber",
            "eth_getLogs",
        ):
            with (
                self.subTest(method=method),
                patch(
                    "app.index_events.rpc_call",
                    side_effect=lambda name, params, settings, method=method: (
                        None if name == method else self.rpc(name, params, settings)
                    ),
                ),
            ):
                with self.assertRaises(HTTPException):
                    indexer.sync_batch(10, 5)
                self.assertEqual(indexer.cursor(10)["next_block"], 11)
        self.fail = True
        with (
            patch("app.timeline_sync.time.time", return_value=1000),
            self.assertLogs("app.timeline_sync"),
        ):
            self.api.get(self.url)
            page = self.api.get(self.url).json()
        self.assertEqual(page["sync_state"], "failed")
        self.assertEqual(len(page["items"]), 1)
        self.fail = False
        self.api.get(self.url)
        self.assertEqual(self.scans[-1], (11, 12))
        self.assertEqual(len(self.fetch_rows()), 2)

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

    def funds(self, view="transactions", **params):
        with patch("app.routes.funds.wallet_for", return_value=self.actor):
            response = self.api.get(
                "/api/funds/" + view, params={"registry": self.registry, "refresh": False, **params}
            )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.headers["cache-control"], "no-store")
        return response.json()

    def test_account_history_and_exact_totals(self):
        amount = 2**200 + 3
        self.emit("Settled", 10, 0, [self.milestone + 1], [0, amount])
        tx = self.emit("Settled", 11, 0, [self.milestone], [25, 75])
        self.emit("RulingIssued", 11, 1, [self.milestone], [75], tx=tx)
        self.emit("Withdrawal", 11, 2, [self.freelancer], [amount + 75])
        self.emit("Withdrawal", 12, 0, [self.client_wallet], [25])
        self.emit("Withdrawal", 12, 1, [self.client_wallet], [999])
        self.entries[-1]["address"] = self.disputes
        self.indexer().sync_batch(10, 10)
        self.assertEqual(len(self.fetch_rows()), 3)
        self.assertEqual([r["kind"] for r in self.funds()["items"]], ["withdrawal", "refund"])
        self.actor = self.freelancer
        summary = self.funds("summary")
        self.assertEqual(summary["incoming"], str(amount + 75))
        self.assertEqual(summary["withdrawn"], str(amount + 75))
        first = self.funds(limit=1)
        self.assertIsNone(first["items"][0]["project_id"])
        self.assertEqual(first["items"], self.funds("withdrawals")["items"])
        rest = self.funds(before=first["next_cursor"])
        self.assertEqual([r["kind"] for r in rest["items"]], ["award", "approval"])
        self.assertEqual(
            self.funds(project_id=self.project, kind="award")["items"], rest["items"][:1]
        )
        self.assertEqual(self.funds(until=1700000011)["items"], rest["items"][1:])
        self.actor = self.arbitrator
        self.assertEqual(self.funds()["items"], [])
        self.assertEqual(self.funds("summary")["incoming"], "0")

    def test_pre_upgrade_cursor_backfills_without_replaying_project_rows(self):
        from app.models import index_cursors

        indexer = self.indexer()
        indexer.cursor(10)
        with self.engine.begin() as conn:
            conn.execute(update(index_cursors).filter_by(**indexer.scope).values(next_block=12))
        self.emit("Withdrawal", 10, 0, [self.actor], [99])
        self.emit("Delivered", 11, 0, [self.milestone], [bytes(32)])
        self.emit("Withdrawal", 12, 0, [self.actor], [55])
        self.assertTrue(indexer.sync_batch(10, 1))
        self.assertEqual(indexer.cursor(10)["next_block"], 12)
        self.assertTrue(indexer.sync_batch(10, 5))
        self.assertFalse(indexer.sync_batch(10, 5))
        self.assertEqual(self.fetch_rows(), [])
        self.assertEqual(self.funds("summary")["withdrawn"], "154")
        indexer.rebuild(10)
        self.assertEqual(self.funds()["items"], [])


if __name__ == "__main__":
    unittest.main()
