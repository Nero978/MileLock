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
