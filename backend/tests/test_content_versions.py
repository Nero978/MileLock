import os
import secrets
import unittest
from unittest.mock import patch

from eth_account import Account
from eth_account.messages import encode_defunct
from eth_utils import to_checksum_address
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from app.core.config import Settings
from app.db.base import metadata
from app.db.session import get_engine
from app.main import app
from app.utils.content_hash import content_hash

CONTRACT = to_checksum_address("0x2222222222222222222222222222222222222222")
CHAIN_ID = 11155111
FIELDS = {
    "name": "Website redesign",
    "scope": "Build landing page",
    "acceptance": "Matches mockups",
    "links": "https://example.com/brief",
}


def delegated(tx, *, mode=bytes(32), copies=1, value=0):
    from eth_abi import encode

    execution = bytes.fromhex(tx["to"][2:]) + value.to_bytes(32) + bytes.fromhex(tx["input"][2:])
    return {
        "type": "0x2",
        "to": "0xdb9B1e94B5b69Df7e401DDbedE43491141047dB3",
        "input": "0xcef6d209"
        + encode(
            ["bytes[]", "bytes32[]", "bytes[]"],
            [[b"context"] * copies, [mode] * copies, [execution] * copies],
        ).hex(),
    }


class ContentVersionTest(unittest.TestCase):
    def setUp(self):
        if os.getenv("MILELOCK_TEST_MYSQL") == "1":
            self.engine = get_engine()
        else:
            self.engine = create_engine(
                "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
            )
            metadata.create_all(self.engine)
            self.addCleanup(self.engine.dispose)
        # CI shares one database. Isolate both version numbering and transaction hashes.
        self.subject_key = f"milestone:{secrets.randbits(64)}"
        self.tx_hash = "0x" + secrets.token_hex(32)
        self.secret = secrets.token_hex(32)
        self.settings = Settings(
            auth_origin="https://demo.milelock.test",
            auth_jwt_secret=self.secret,
            chain_id=CHAIN_ID,
            chain_rpc_url="http://127.0.0.1:8545",
        )
        self.wallet = Account.create()
        self.other = Account.create()
        for target in (
            "app.routes.auth.service.get_engine",
            "app.routes.content.service.get_engine",
        ):
            self.enterContext(patch(target, return_value=self.engine))
        for target in (
            "app.routes.auth.service.get_settings",
            "app.routes.auth.dependencies.get_settings",
            "app.routes.content.service.get_settings",
        ):
            self.enterContext(patch(target, return_value=self.settings))
        self.receipt = {
            "transactionHash": self.tx_hash,
            "status": "0x1",
            "to": CONTRACT,
            "logs": [],
        }
        self.enterContext(
            patch("app.routes.content.service.fetch_receipt", side_effect=self._receipt)
        )
        self.api = self.enterContext(
            TestClient(app, base_url=self.settings.origin, headers={"Origin": self.settings.origin})
        )

    def _receipt(self, tx_hash, settings=None):
        if tx_hash.lower() != self.tx_hash:
            from fastapi import HTTPException

            raise HTTPException(status_code=400, detail="Transaction receipt not found")
        return self.receipt

    def login(self, wallet=None):
        account = wallet or self.wallet
        challenge = self.api.post("/api/auth/challenge", json={"address": account.address}).json()
        signature = account.sign_message(encode_defunct(text=challenge["message"]))
        result = self.api.post(
            "/api/auth/verify",
            json={
                "nonce": challenge["nonce"],
                "signature": "0x" + bytes(signature.signature).hex(),
            },
        )
        self.assertEqual(result.status_code, 200, result.text)
        return result.json()["access_token"]

    def auth(self, token):
        return {"Authorization": f"Bearer {token}"}

    def draft_body(self):
        return {
            "kind": "milestone_terms",
            "chain_id": CHAIN_ID,
            "contract_address": CONTRACT,
            "subject_key": self.subject_key,
            "fields": FIELDS,
        }

    def test_hash_endpoint_and_draft_confirm_flow(self):
        hashed = self.api.post(
            "/api/content/hash",
            json={"kind": "milestone_terms", "fields": FIELDS},
        )
        self.assertEqual(hashed.status_code, 200, hashed.text)
        self.assertEqual(hashed.json()["content_hash"], content_hash("milestone_terms", FIELDS))

        token = self.login()
        draft = self.api.post(
            "/api/content/versions", json=self.draft_body(), headers=self.auth(token)
        )
        self.assertEqual(draft.status_code, 200, draft.text)
        body = draft.json()
        self.assertEqual(body["status"], "draft")
        self.assertEqual(body["version_no"], 1)
        self.assertEqual(body["content_hash"], hashed.json()["content_hash"])

        confirmed = self.api.post(
            f"/api/content/versions/{body['id']}/confirm",
            json={"chain_id": CHAIN_ID, "contract_address": CONTRACT, "tx_hash": self.tx_hash},
            headers=self.auth(token),
        )
        self.assertEqual(confirmed.status_code, 200, confirmed.text)
        self.assertEqual(confirmed.json()["status"], "confirmed")
        self.assertEqual(confirmed.json()["tx_hash"], self.tx_hash)

        listed = self.api.get(
            "/api/content/versions",
            params={
                "kind": "milestone_terms",
                "chain_id": CHAIN_ID,
                "contract_address": CONTRACT,
                "subject_key": self.subject_key,
            },
            headers=self.auth(token),
        )
        self.assertEqual(listed.status_code, 200, listed.text)
        self.assertEqual(len(listed.json()), 1)

    def test_rejects_tamper_wrong_tx_duplicate_and_confirmed_edit(self):
        token = self.login()
        draft = self.api.post(
            "/api/content/versions", json=self.draft_body(), headers=self.auth(token)
        ).json()

        self.receipt = {"status": "0x0", "to": CONTRACT, "logs": []}
        failed = self.api.post(
            f"/api/content/versions/{draft['id']}/confirm",
            json={"chain_id": CHAIN_ID, "contract_address": CONTRACT, "tx_hash": self.tx_hash},
            headers=self.auth(token),
        )
        self.assertEqual(failed.status_code, 400)

        self.receipt = {
            "status": "0x1",
            "to": to_checksum_address("0x3333333333333333333333333333333333333333"),
            "logs": [],
        }
        wrong_contract = self.api.post(
            f"/api/content/versions/{draft['id']}/confirm",
            json={"chain_id": CHAIN_ID, "contract_address": CONTRACT, "tx_hash": self.tx_hash},
            headers=self.auth(token),
        )
        self.assertEqual(wrong_contract.status_code, 400)

        self.receipt = {"status": "0x1", "to": CONTRACT, "logs": []}
        wrong_chain = self.api.post(
            f"/api/content/versions/{draft['id']}/confirm",
            json={"chain_id": 1, "contract_address": CONTRACT, "tx_hash": self.tx_hash},
            headers=self.auth(token),
        )
        self.assertEqual(wrong_chain.status_code, 400)

        other = self.login(self.other)
        foreign = self.api.post(
            f"/api/content/versions/{draft['id']}/confirm",
            json={"chain_id": CHAIN_ID, "contract_address": CONTRACT, "tx_hash": self.tx_hash},
            headers=self.auth(other),
        )
        self.assertEqual(foreign.status_code, 403)

        ok = self.api.post(
            f"/api/content/versions/{draft['id']}/confirm",
            json={"chain_id": CHAIN_ID, "contract_address": CONTRACT, "tx_hash": self.tx_hash},
            headers=self.auth(token),
        )
        self.assertEqual(ok.status_code, 200, ok.text)

        duplicate = self.api.post(
            f"/api/content/versions/{draft['id']}/confirm",
            json={"chain_id": CHAIN_ID, "contract_address": CONTRACT, "tx_hash": self.tx_hash},
            headers=self.auth(token),
        )
        self.assertEqual(duplicate.status_code, 409)

        edited = self.api.patch(
            f"/api/content/versions/{draft['id']}",
            json={"kind": "milestone_terms", "fields": {**FIELDS, "name": "Changed"}},
            headers=self.auth(token),
        )
        self.assertEqual(edited.status_code, 409)

        replacement = self.api.post(
            "/api/content/versions",
            json={**self.draft_body(), "fields": {**FIELDS, "name": "Changed"}},
            headers=self.auth(token),
        )
        self.assertEqual(replacement.status_code, 200, replacement.text)
        self.assertEqual(replacement.json()["version_no"], 2)
        self.assertEqual(replacement.json()["status"], "draft")

    def test_hash_only_records_remain_displayable(self):
        token = self.login()
        digest = content_hash("delivery", {"summary": "zip", "links": "ipfs://x", "notes": ""})
        created = self.api.post(
            "/api/content/versions/hash-only",
            json={
                "kind": "delivery",
                "chain_id": CHAIN_ID,
                "contract_address": CONTRACT,
                "subject_key": self.subject_key,
                "content_hash": digest,
                "tx_hash": self.tx_hash,
            },
            headers=self.auth(token),
        )
        self.assertEqual(created.status_code, 200, created.text)
        body = created.json()
        self.assertEqual(body["status"], "confirmed")
        self.assertIsNone(body["payload"])
        self.assertEqual(body["content_hash"], digest)

    def test_ambiguous_recovery_leaves_both_drafts_pending(self):
        auth = self.auth(self.login())
        for suffix in ["a", "b"]:
            draft = self.api.post(
                "/api/content/versions",
                headers=auth,
                json={**self.draft_body(), "subject_key": self.subject_key + suffix},
            ).json()
        result = self.api.post(
            "/api/content/terms/recover",
            headers=auth,
            params={"content_hash": draft["content_hash"]},
            json={
                "chain_id": CHAIN_ID,
                "contract_address": CONTRACT,
                "tx_hash": self.tx_hash,
                "terms": {"project_id": 1, "registry": CONTRACT},
            },
        )
        self.assertEqual(result.json()["detail"], "No unique matching draft")

    def test_recover_forwarded_milestone_at_receipt_block(self):
        from eth_abi import encode
        from eth_utils import keccak

        auth = self.auth(self.login())
        pid = secrets.randbits(64) + 1
        draft = self.api.post("/api/content/versions", headers=auth, json=self.draft_body()).json()
        self.receipt.update(
            to=self.wallet.address,
            blockNumber="0x123",
            logs=[
                {
                    "address": CONTRACT,
                    "topics": ["0x" + keccak(text="TermsRecorded(uint256,uint64)").hex(), hex(3)],
                    "data": hex(1),
                }
            ],
        )
        tx = {
            "from": self.wallet.address,
            "to": self.wallet.address,
            "hash": self.tx_hash,
            "chainId": hex(CHAIN_ID),
            "type": "0x4",
            "input": "0xabcd",
        }
        self.enterContext(
            patch("app.routes.content.terms.require_participant", return_value=("client", {}))
        )

        def rpc(method, params, settings):
            if method == "eth_getTransactionByHash":
                return tx
            self.assertEqual(params[1], "0x123")
            return (
                "0x"
                + encode(
                    ["uint256", "uint256", "uint64", "uint64", "bytes32"],
                    [pid, 200, 999, 1, _digest],
                ).hex()
            )

        self.enterContext(patch("app.routes.content.terms.rpc_call", side_effect=rpc))
        valid = bytes.fromhex(draft["content_hash"][2:])
        for _digest, status in [(bytes(32), 409), (valid, 200), (valid, 200)]:
            result = self.api.post(
                "/api/content/terms/recover",
                headers=auth,
                params={"content_hash": draft["content_hash"]},
                json={
                    "chain_id": CHAIN_ID,
                    "contract_address": CONTRACT,
                    "tx_hash": self.tx_hash,
                    "terms": {"project_id": pid, "registry": CONTRACT},
                },
            )
            self.assertEqual(result.status_code, status, result.text)
            if status == 200:
                self.assertEqual(result.json()["id"], draft["id"])

    def test_terms_check_calldata_and_limit_shared_reads_to_participants(self):
        self.check_terms_binding(False)

    def test_delegated_terms_check_calldata_and_limit_shared_reads_to_participants(self):
        self.check_terms_binding(True)

    def check_terms_binding(self, delegate):
        from eth_abi import encode
        from eth_utils import keccak

        project_id = secrets.randbits(64) + 1
        token = self.login()
        other = self.login(self.other)
        draft = self.api.post(
            "/api/content/versions", json=self.draft_body(), headers=self.auth(token)
        ).json()
        self.receipt["logs"] = [
            {
                "address": CONTRACT,
                "topics": ["0x" + keccak(text="TermsRecorded(uint256,uint64)").hex(), hex(3)],
                "data": hex(1),
            }
        ]
        tx = {
            "from": self.wallet.address,
            "hash": self.tx_hash,
            "chainId": hex(CHAIN_ID),
            "to": CONTRACT,
        }
        participants = self.enterContext(
            patch(
                "app.utils.chain.read_project_roles",
                return_value={
                    "client": self.wallet.address,
                    "freelancer": CONTRACT,
                    "arbitrator": CONTRACT,
                },
            )
        )
        self.enterContext(patch("app.routes.content.terms.rpc_call", return_value=tx))
        url = f"/api/content/versions/{draft['id']}/confirm"
        context = {"project_id": str(project_id), "registry": CONTRACT}
        request = {
            "chain_id": CHAIN_ID,
            "contract_address": CONTRACT,
            "tx_hash": self.tx_hash,
            "terms": context,
        }
        for digest, expected in [(bytes(32), 409), (bytes.fromhex(draft["content_hash"][2:]), 200)]:
            tx["input"] = (
                "0x"
                + keccak(text="addMilestone(uint256,uint256,uint64,bytes32)")[:4].hex()
                + encode(
                    ["uint256", "uint256", "uint64", "bytes32"],
                    [project_id, 2**100, 2000000000, digest],
                ).hex()
            )
            if delegate:
                tx.update(delegated({**tx, "to": CONTRACT}))
                self.receipt["to"] = tx["to"]
            result = self.api.post(url, json=request, headers=self.auth(token))
            self.assertEqual(result.status_code, expected, result.text)
        retry = self.api.post(url, json=request, headers=self.auth(token))
        self.assertEqual(retry.status_code, 200, retry.text)
        self.assertEqual(retry.json()["id"], draft["id"])
        params = {**context, "chain_id": CHAIN_ID, "milestone_id": "3"}
        result = self.api.get("/api/content/terms", params=params, headers=self.auth(other))
        self.assertEqual(result.status_code, 403)
        participants.return_value["freelancer"] = self.other.address
        result = self.api.get("/api/content/terms", params=params, headers=self.auth(other))
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(result.json()[0]["content"]["payload"], FIELDS)
        self.assertEqual(result.json()[0]["amount"], str(2**100))
        self.assertEqual(result.json()[0]["proposal_id"], "0")
        query = {k: v for k, v in self.draft_body().items() if k != "fields"}
        result = self.api.get("/api/content/versions", params=query, headers=self.auth(other))
        self.assertEqual(result.json(), [])

    def test_change_binding_uses_chain_base_and_checks_project(self):
        self.check_change(False)

    def test_forwarded_change_requires_author_approval(self):
        self.check_change(True)

    def test_delegated_change(self):
        self.check_change(True, delegate=True)

    def check_change(self, wrapped, delegate=False):
        from eth_abi import encode
        from eth_utils import keccak

        manager = to_checksum_address("0x" + "3" * 40)
        token = self.login()
        project_id = secrets.randbits(64) + 1
        draft = self.api.post(
            "/api/content/versions",
            json={
                **self.draft_body(),
                "kind": "change_order",
                "contract_address": manager,
                "fields": {
                    "reason": "New layout",
                    "scope": "Updated",
                    "links": "ipfs://new",
                    "acceptance": "Review",
                },
            },
            headers=self.auth(token),
        ).json()
        digest = bytes.fromhex(draft["content_hash"][2:])
        self.receipt.update(
            to=manager,
            logs=[
                {
                    "address": manager,
                    "topics": [
                        "0x" + keccak(text="Proposed(uint256,uint256)").hex(),
                        hex(42),
                        hex(7),
                    ],
                }
            ],
        )
        self.enterContext(
            patch(
                "app.utils.chain.read_project_roles",
                return_value={
                    "client": CONTRACT,
                    "freelancer": self.wallet.address,
                    "arbitrator": manager,
                },
            )
        )
        tx = {
            "hash": self.tx_hash,
            "from": self.wallet.address,
            "to": manager,
            "chainId": hex(CHAIN_ID),
            "input": "0x"
            + keccak(text="propose(uint256,uint256,uint64,bytes32)")[:4].hex()
            + encode(["uint256", "uint256", "uint64", "bytes32"], [7, 120, 999, digest]).hex(),
        }

        def rpc(method, params, settings):
            if method == "eth_getTransactionByHash":
                return tx
            outputs = {
                "changeOrders()": (["address"], [manager]),
                "registry()": (["address"], [CONTRACT]),
                "proposals(uint256)": (
                    ["uint256", "uint256", "uint64", "uint64", "bytes32", "bool", "bool", "bool"],
                    [7, 120, 4, 999, digest, False, True, False],
                ),
                "getTerms(uint256)": (
                    ["uint256", "uint256", "uint64", "uint64", "bytes32"],
                    [project_id, 100, 888, 4, bytes(32)],
                ),
            }
            for name, args in outputs.items():
                if params[0]["data"][2:10] == keccak(text=name).hex()[:8]:
                    return "0x" + encode(*args).hex()
            self.fail("Unexpected call")

        self.enterContext(patch("app.routes.content.terms.rpc_call", side_effect=rpc))
        if wrapped:
            if delegate:
                tx.update(delegated(tx))
            else:
                tx.update(to=self.wallet.address, type="0x4", input="0x1234")
            self.receipt["to"] = tx["to"]
            self.receipt["logs"].append(
                {
                    "address": manager,
                    "data": hex(1),
                    "topics": [
                        "0x" + keccak(text="ApprovalSet(uint256,address,bool)").hex(),
                        f"0x{42:064x}",
                        f"0x{int(self.wallet.address, 16):064x}",
                    ],
                }
            )
        for pid, expected in [(project_id + 1, 409), (project_id, 200)]:
            result = self.api.post(
                f"/api/content/versions/{draft['id']}/confirm",
                json={
                    "chain_id": CHAIN_ID,
                    "contract_address": manager,
                    "tx_hash": self.tx_hash,
                    "terms": {"project_id": str(pid), "registry": CONTRACT},
                },
                headers=self.auth(token),
            )
            self.assertEqual(result.status_code, expected, result.text)
        item = self.api.get(
            "/api/content/terms",
            params={
                "registry": CONTRACT,
                "project_id": str(project_id),
                "milestone_id": 7,
                "chain_id": CHAIN_ID,
            },
            headers=self.auth(token),
        ).json()[0]
        self.assertEqual((item["proposal_id"], item["base_version"]), ("42", "4"))
        self.assertEqual(item["content"]["payload"]["reason"], "New layout")

    def setup_activity(self):
        self.context = {
            "registry": CONTRACT,
            "project_id": secrets.randbits(63) + 1,
            "milestone_id": 7,
        }
        self.escrow = "0x" + "33" * 20
        self.disputes = "0x" + "44" * 20
        self.arb = Account.create()
        self.roles = {
            "client": self.wallet.address,
            "freelancer": self.other.address,
            "arbitrator": self.arb.address,
        }
        self.tokens = {
            key: self.login(user)
            for key, user in [
                ("client", self.wallet),
                ("freelancer", self.other),
                ("arbitrator", self.arb),
            ]
        }
        self.enterContext(patch("app.utils.chain.read_project_roles", return_value=self.roles))

        def read(contract, getter, args, outputs, settings):
            return {
                "changeOrders()": (CONTRACT,),
                "escrow()": (self.escrow,),
                "disputeResolution()": (self.disputes,),
                "registry()": (CONTRACT,),
                "getTerms(uint256)": (self.context["project_id"], 100, 1700000000, 2, b""),
            }[getter]

        self.enterContext(patch("app.routes.content.activity.read", side_effect=read))
        self.rpc = self.enterContext(patch("app.routes.content.activity.rpc_call"))

    def history(self, token):
        return self.api.get(
            "/api/content/activity",
            params={**self.context, "chain_id": CHAIN_ID},
            headers=self.auth(token),
        )

    def publish_activity(
        self, role, kind, fields, index, method, types, args, logs, expected=200, *, envelope=None
    ):
        from eth_abi import encode
        from eth_utils import keccak

        contract = self.disputes if kind in ("ruling", "evidence") else self.escrow
        headers = self.auth(self.tokens[role])
        self.tx_hash = "0x" + secrets.token_hex(32)
        base = {"chain_id": CHAIN_ID, "contract_address": contract}
        draft = self.api.post(
            "/api/content/versions",
            headers=headers,
            json={**base, "kind": kind, "fields": fields, "subject_key": self.tx_hash},
        ).json()
        signature = method + "(uint256," + ",".join(types) + ")"
        self.rpc.return_value = {
            "from": self.roles[role],
            "to": contract,
            "hash": self.tx_hash,
            "chainId": hex(CHAIN_ID),
            "input": "0x"
            + keccak(text=signature)[:4].hex()
            + encode(["uint256", *types], [7, *args]).hex(),
        }
        self.receipt.update(
            to=contract,
            transactionHash=self.tx_hash,
            blockNumber="0x50",
            transactionIndex=hex(index),
            logs=[],
        )
        for owner, event, data in logs:
            topics = ["0x" + keccak(text=event).hex(), f"0x{7:064x}"]
            if event.startswith("EvidenceSubmitted"):
                topics.append(f"0x{int(self.roles[role], 16):064x}")
            self.receipt["logs"].append({"address": owner, "topics": topics, "data": data})
        if getattr(self, "delegate", False):
            envelope = delegated(self.rpc.return_value)
        if envelope:
            self.rpc.return_value.update(envelope)
            self.receipt["to"] = envelope["to"]
        url = f"/api/content/versions/{draft['id']}/confirm"
        body = {**base, "activity": self.context, "tx_hash": self.tx_hash}
        result = self.api.post(url, json=body, headers=headers)
        self.assertEqual(result.status_code, expected, result.text)
        if expected == 200:
            self.assertEqual(self.api.post(url, json=body, headers=headers).status_code, 200)
        return draft["content_hash"]

    def test_delivery_rework_resubmission_and_approval(self):
        self.check_delivery_rework_resubmission_and_approval(False)

    def test_delegated_delivery_rework_resubmission_and_approval(self):
        self.check_delivery_rework_resubmission_and_approval(True)

    def check_delivery_rework_resubmission_and_approval(self, delegate):
        self.delegate = delegate
        self.setup_activity()

        def deliver(index):
            fields = {
                "summary": "Build",
                "links": "https://example.org/build",
                "submissionId": str(index),
            }
            digest = content_hash("delivery", fields)
            return self.publish_activity(
                "freelancer",
                "delivery",
                fields,
                index,
                "submit",
                ["uint64", "bytes32"],
                [2, bytes.fromhex(digest[2:])],
                [(self.escrow, "Delivered(uint256,bytes32)", digest)],
            )

        first = deliver(1)
        # A delayed feedback sync must still sort before the second delivery.
        second = deliver(3)
        self.assertNotEqual(first, second)
        self.publish_activity(
            "client",
            "rework",
            {"summary": "Fix chart", "deliveryHash": first},
            2,
            "requestRework",
            ["bytes32"],
            [bytes.fromhex(first[2:])],
            [(self.escrow, "ReworkRequested(uint256)", "0x")],
        )
        self.publish_activity(
            "client",
            "approval",
            {"deliveryHash": second},
            4,
            "approve",
            ["bytes32"],
            [bytes.fromhex(second[2:])],
            [(self.escrow, "Settled(uint256,uint256,uint256)", f"0x{0:064x}{100:064x}")],
        )
        for token in self.tokens.values():
            result = self.history(token)
            self.assertEqual(result.headers["Cache-Control"], "no-store")
            rows = result.json()
            self.assertEqual([r["chain_digest"] for r in rows], [first, first, second, second])
            self.assertEqual(
                [r["content"]["payload"].get("summary") for r in rows],
                ["Build", "Fix chart", "Build", None],
            )
            self.assertEqual(rows[0]["content"]["payload"]["submissionId"], "1")
            self.assertEqual(rows[2]["content"]["payload"]["submissionId"], "3")
            self.assertEqual(rows[-1]["freelancer_share"], "100")

    def test_append_evidence_and_bind_ruling(self):
        self.check_append_evidence_and_bind_ruling(False)

    def test_delegated_append_evidence_and_bind_ruling(self):
        self.check_append_evidence_and_bind_ruling(True)

    def check_append_evidence_and_bind_ruling(self, delegate):
        self.delegate = delegate
        self.setup_activity()
        for i, (actor, method) in enumerate(
            [("client", "openDispute"), ("freelancer", "submitEvidence")]
        ):
            fields = {"summary": actor, "links": "https://example.org/proof"}
            digest = content_hash("evidence", fields)
            self.publish_activity(
                actor,
                "evidence",
                fields,
                i,
                method,
                ["bytes32"],
                [bytes.fromhex(digest[2:])],
                [(self.disputes, "EvidenceSubmitted(uint256,address,bytes32)", digest)],
            )
        self.assertEqual(self.history(self.login(Account.create())).status_code, 403)
        logs = [
            (self.escrow, "Settled(uint256,uint256,uint256)", f"0x{25:064x}{75:064x}"),
            (self.disputes, "RulingIssued(uint256,uint256)", f"0x{75:064x}"),
        ]
        for actor, share, status in [
            ("client", 75, 403),
            ("arbitrator", 50, 409),
            ("arbitrator", 75, 200),
        ]:
            self.publish_activity(
                actor,
                "ruling",
                {"summary": "Partial work", "share": str(share)},
                3,
                "rule",
                ["uint256"],
                [75],
                logs,
                status,
            )
        rows = self.history(self.tokens["client"]).json()
        self.assertEqual(
            [item["content"]["kind"] for item in rows], ["evidence", "evidence", "ruling"]
        )
        self.assertEqual(rows[-1]["content"]["tx_hash"], self.tx_hash)
        self.assertEqual((rows[-1]["client_share"], rows[-1]["freelancer_share"]), ("25", "75"))

    def test_invalid_delegated_delivery(self):
        self.setup_activity()
        fields = {"summary": "Build"}
        digest = content_hash("delivery", fields)
        call = {"to": self.escrow, "input": f"0x3dea8537{7:064x}{2:064x}{digest[2:]}"}
        for envelope in (
            delegated({**call, "input": "0xdeadbeef"}),
            {**delegated(call), "to": self.other.address},
            delegated(call, copies=2),
            delegated(call, value=1),
            delegated(call, mode=bytes([1]) + bytes(31)),
            delegated({**call, "to": self.disputes}),
            {**delegated(call), "input": "0xcef6d209deadbeef"},
        ):
            self.publish_activity(
                "freelancer",
                "delivery",
                fields,
                1,
                "submit",
                ["uint64", "bytes32"],
                [2, bytes.fromhex(digest[2:])],
                [(self.escrow, "Delivered(uint256,bytes32)", digest)],
                409,
                envelope=envelope,
            )

    def test_executor_ruling_requires_matching_trusted_events(self):
        self.setup_activity()
        wrapper = {"type": "0x4", "to": "0x" + "55" * 20, "input": "0xcef6d209deadbeef"}
        settled = (self.escrow, "Settled(uint256,uint256,uint256)", f"0x{60:064x}{40:064x}")
        ruling = (self.disputes, "RulingIssued(uint256,uint256)", f"0x{40:064x}")
        logs = [settled, ruling]

        def publish(events, status=409, envelope=wrapper):
            self.publish_activity(
                "arbitrator",
                "ruling",
                {"summary": "Partial work", "share": "40"},
                3,
                "rule",
                ["uint256"],
                [40],
                events,
                status,
                envelope=envelope,
            )

        publish([settled], 400)
        publish([ruling])
        publish([settled, ruling, ruling])
        publish([settled, (wrapper["to"], *ruling[1:])], 400)
        publish([settled, (*ruling[:2], f"0x{41:064x}")])
        publish(logs, envelope={**wrapper, "type": "0x2"})
        publish(logs, envelope={**wrapper, "from": self.roles["client"]})
        publish(logs, envelope={**wrapper, "to": self.disputes})
        publish(logs, 200)
        for token in self.tokens.values():
            (row,) = self.history(token).json()
            self.assertEqual(row["content"]["payload"]["summary"], "Partial work")
            self.assertEqual(row["content"]["tx_hash"], self.tx_hash)
            self.assertEqual((row["client_share"], row["freelancer_share"]), ("60", "40"))

    def test_mismatched_evidence_and_unrelated_settlement_are_rejected(self):
        self.setup_activity()
        fields = {"summary": "original"}
        digest = content_hash("evidence", fields)
        self.publish_activity(
            "client",
            "evidence",
            fields,
            1,
            "submitEvidence",
            ["bytes32"],
            [bytes.fromhex(digest[2:])],
            [(self.disputes, "EvidenceSubmitted(uint256,address,bytes32)", "0x" + "00" * 32)],
            409,
        )
        self.publish_activity(
            "arbitrator",
            "ruling",
            {"summary": "Refund", "share": "0"},
            2,
            "rule",
            ["uint256"],
            [0],
            [
                (self.disputes, "Settled(uint256,uint256,uint256)", f"0x{100:064x}{0:064x}"),
                (self.disputes, "RulingIssued(uint256,uint256)", f"0x{0:064x}"),
            ],
            409,
        )
        self.assertEqual(self.history(self.tokens["arbitrator"]).json(), [])
