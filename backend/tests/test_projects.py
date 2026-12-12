import os
import secrets
import unittest
from unittest.mock import patch

from eth_account import Account
from eth_account.messages import encode_defunct
from eth_utils import to_checksum_address
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from app.core.config import Settings
from app.db.base import metadata
from app.db.session import get_engine
from app.main import app
from app.utils.chain import role_of

REGISTRY = to_checksum_address("0x1111111111111111111111111111111111111111")
CHAIN_ID = 11155111


class ProjectProfileTest(unittest.TestCase):
    def setUp(self):
        if os.getenv("MILELOCK_TEST_MYSQL") == "1":
            self.engine = get_engine()
        else:
            self.engine = create_engine(
                "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
            )
            metadata.create_all(self.engine)
            self.addCleanup(self.engine.dispose)
        self.secret = secrets.token_hex(32)
        self.settings = Settings(
            auth_origin="https://demo.milelock.test",
            auth_jwt_secret=self.secret,
            chain_id=CHAIN_ID,
            chain_rpc_url="http://127.0.0.1:8545",
        )
        self.client_wallet = Account.create()
        self.freelancer = Account.create()
        self.arbitrator = Account.create()
        self.outsider = Account.create()
        self.project = {
            "client": self.client_wallet.address,
            "freelancer": self.freelancer.address,
            "arbitrator": self.arbitrator.address,
            "accepted": True,
            "milestone_count": 1,
        }
        for target in (
            "app.routes.auth.service.get_engine",
            "app.routes.projects.service.get_engine",
        ):
            self.enterContext(patch(target, return_value=self.engine))
        for target in (
            "app.routes.auth.service.get_settings",
            "app.routes.auth.dependencies.get_settings",
            "app.routes.projects.service.get_settings",
        ):
            self.enterContext(patch(target, return_value=self.settings))
        self.enterContext(
            patch("app.routes.projects.service.require_participant", side_effect=self._participant)
        )
        self.enterContext(
            patch("app.routes.projects.service.require_client", side_effect=self._client)
        )
        self.api = self.enterContext(
            TestClient(app, base_url=self.settings.origin, headers={"Origin": self.settings.origin})
        )

    def _participant(self, registry, project_id, wallet, settings=None):
        role = role_of(self.project, wallet)
        if role is None:
            raise HTTPException(status_code=403, detail="Wallet is not a project participant")
        return role, self.project

    def _client(self, registry, project_id, wallet, settings=None):
        role, project = self._participant(registry, project_id, wallet, settings)
        if role != "client":
            raise HTTPException(status_code=403, detail="Only the project client may edit details")
        return project

    def login(self, wallet):
        challenge = self.api.post("/api/auth/challenge", json={"address": wallet.address}).json()
        signature = wallet.sign_message(encode_defunct(text=challenge["message"]))
        result = self.api.post(
            "/api/auth/verify",
            json={
                "nonce": challenge["nonce"],
                "signature": "0x" + bytes(signature.signature).hex(),
            },
        )
        self.assertEqual(result.status_code, 200, result.text)
        return result.json()["access_token"]

    def path(self, project_id=1):
        return f"/api/projects/{CHAIN_ID}/{REGISTRY}/{project_id}"

    def test_client_can_write_and_participants_can_read(self):
        token = self.login(self.client_wallet)
        payload = {
            "name": "Marketing site",
            "brief": "Landing page for a cafe",
            "requirements": "Mobile first, Chinese and English",
        }
        created = self.api.put(
            self.path(),
            json=payload,
            headers={"Authorization": f"Bearer {token}"},
        )
        self.assertEqual(created.status_code, 200, created.text)
        body = created.json()
        self.assertEqual(body["name"], payload["name"])
        self.assertEqual(body["registry_address"], REGISTRY)

        for wallet in (self.client_wallet, self.freelancer, self.arbitrator):
            access = self.login(wallet)
            result = self.api.get(self.path(), headers={"Authorization": f"Bearer {access}"})
            self.assertEqual(result.status_code, 200, result.text)
            self.assertEqual(result.json()["requirements"], payload["requirements"])

    def test_rejects_guest_and_non_participant(self):
        self.assertEqual(self.api.get(self.path()).status_code, 401)

        outsider = self.login(self.outsider)
        self.assertEqual(
            self.api.get(self.path(), headers={"Authorization": f"Bearer {outsider}"}).status_code,
            403,
        )

        freelancer = self.login(self.freelancer)
        forbidden = self.api.put(
            self.path(),
            json={"name": "Nope", "brief": "", "requirements": ""},
            headers={"Authorization": f"Bearer {freelancer}"},
        )
        self.assertEqual(forbidden.status_code, 403)

    def test_missing_profile_returns_empty_shell_for_participants(self):
        access = self.login(self.freelancer)
        result = self.api.get(self.path(9), headers={"Authorization": f"Bearer {access}"})
        self.assertEqual(result.status_code, 200, result.text)
        body = result.json()
        self.assertEqual(body["name"], "")
        self.assertEqual(body["project_id"], 9)
        self.assertEqual(body["created_at"], 0)
