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

    def test_terms_check_calldata_and_limit_shared_reads_to_participants(self):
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
