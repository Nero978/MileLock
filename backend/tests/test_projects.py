import os
import secrets
import unittest
from unittest.mock import patch

from eth_account import Account
from eth_account.messages import encode_defunct
from eth_utils import to_checksum_address
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, update
from sqlalchemy.pool import StaticPool

from app.core.config import Settings
from app.db.base import metadata
from app.db.session import get_engine
from app.main import app
from app.models import project_profiles, users
from app.utils.chain import role_of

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
        # MySQL tests share a schema, so isolate each project ID namespace.
        self.registry = to_checksum_address("0x" + secrets.token_hex(20))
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
        self.projects_by_id = {}
        self.milestones = {i: (i, 0) for i in range(1, 7)}
        self.enterContext(patch("app.routes.projects.service.rpc_call", return_value="0x42"))
        self.read = self.enterContext(
            patch("app.routes.projects.status.read", side_effect=self._read)
        )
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
            patch("app.routes.projects.service.require_client", side_effect=self._client)
        )
        self.enterContext(patch("app.routes.projects.service.read_project_count", return_value=6))
        self.enterContext(
            patch(
                "app.routes.projects.service.read_project_roles",
                side_effect=self._project_by_id,
            )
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

    def _read(self, address, signature, args, outputs, settings, *, block):
        self.assertEqual(block, "0x42")
        if signature == "milestoneCount()":
            return (len(self.milestones),)
        if signature == "getTerms(uint256)":
            return (self.milestones[args[0]][0],)
        if signature == "escrows(uint256)":
            return (self.milestones[args[0]][1],)
        self.assertIn(signature, ("changeOrders()", "escrow()"))
        return (self.registry,)

    def _project_by_id(self, registry, project_id, settings=None, *, block="latest"):
        return self.projects_by_id.get(project_id, self.project)

    def add_profile(self, project_id, name):
        with self.engine.begin() as connection:
            connection.execute(
                project_profiles.insert().values(
                    chain_id=CHAIN_ID,
                    registry_address=self.registry,
                    project_id=project_id,
                    name=name,
                    brief="",
                    requirements="",
                    created_at=1,
                    updated_at=1,
                )
            )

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
        return f"/api/projects/{CHAIN_ID}/{self.registry}/{project_id}"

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
        self.assertEqual(body["registry_address"], self.registry)

        wallets = (self.client_wallet, self.freelancer, self.arbitrator)
        tokens = [self.login(wallet) for wallet in wallets]
        with self.engine.begin() as connection:
            for wallet, nickname in zip(
                wallets, ("Client", "Freelancer", "Arbitrator"), strict=True
            ):
                connection.execute(
                    update(users)
                    .where(users.c.wallet_address == wallet.address)
                    .values(nickname=nickname)
                )
        for wallet, access in zip(wallets, tokens, strict=True):
            result = self.api.get(self.path(), headers={"Authorization": f"Bearer {access}"})
            self.assertEqual(result.status_code, 200, result.text)
            self.assertEqual(result.json()["requirements"], payload["requirements"])
            self.assertEqual(
                result.json()["participants"][role_of(self.project, wallet.address)]["nickname"],
                ("Client", "Freelancer", "Arbitrator")[wallets.index(wallet)],
            )

    def test_guest_is_rejected_and_non_participant_only_sees_public_identities(self):
        self.assertEqual(self.api.get(self.path()).status_code, 401)

        outsider = self.login(self.outsider)
        result = self.api.get(self.path(), headers={"Authorization": f"Bearer {outsider}"})
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(result.json()["name"], "")
        self.assertEqual(result.json()["brief"], "")
        self.assertEqual(result.json()["requirements"], "")
        self.assertEqual(
            result.json()["participants"]["client"]["wallet_address"], self.client_wallet.address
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

    def test_project_list_filters_searches_and_cursor_paginates(self):
        self.projects_by_id = {
            6: {**self.project, "accepted": True},
            5: {**self.project, "accepted": True},
            4: {
                **self.project,
                "client": self.outsider.address,
                "freelancer": self.client_wallet.address,
                "accepted": True,
            },
            3: {**self.project, "accepted": False},
            2: {**self.project, "accepted": True},
            1: {**self.project, "accepted": True},
        }
        for project_id, name in (
            (6, "Website refresh"),
            (5, "Website launch"),
            (4, "Website for outsider"),
            (3, "Website draft"),
        ):
            self.add_profile(project_id, name)
        token = self.login(self.client_wallet)
        headers = {"Authorization": f"Bearer {token}"}

        first = self.api.get(
            f"/api/projects/{CHAIN_ID}/{self.registry}",
            params={"title": "website", "role": "client", "status": "accepted", "limit": 1},
            headers=headers,
        )
        self.assertEqual(first.status_code, 200, first.text)
        self.assertEqual(first.json()["projects"][0]["project_id"], "6")
        self.assertEqual(first.json()["projects"][0]["name"], "Website refresh")
        self.assertEqual(first.json()["next"], "5")

        second = self.api.get(
            f"/api/projects/{CHAIN_ID}/{self.registry}",
            params={
                "title": "website",
                "role": "client",
                "status": "accepted",
                "limit": 1,
                "before": first.json()["next"],
            },
            headers=headers,
        )
        self.assertEqual(second.status_code, 200, second.text)
        self.assertEqual(second.json()["projects"][0]["project_id"], "5")
        self.assertIsNone(second.json()["next"])

    def test_status_uses_every_milestone_before_pagination(self):
        self.projects_by_id = {
            6: {**self.project, "milestone_count": 2},
            5: {**self.project, "milestone_count": 2},
            3: {**self.project, "accepted": False, "milestone_count": 0},
            1: {**self.project, "accepted": False},
        }
        self.milestones = {
            1: (6, 3),
            2: (5, 4),
            3: (1, 0),
            4: (2, 4),
            5: (4, 2),
            6: (5, 4),
            7: (6, 1),
        }
        headers = {"Authorization": f"Bearer {self.login(self.client_wallet)}"}

        def page(**params):
            response = self.api.get(
                f"/api/projects/{CHAIN_ID}/{self.registry}", headers=headers, params=params
            )
            self.assertEqual(response.status_code, 200, response.text)
            return response.json()

        expected = ["disputed", "completed", "in_progress", "pending", "completed", "pending"]
        self.assertEqual([p["status"] for p in page()["projects"]], expected)
        self.assertEqual(sum(c.args[1] == "getTerms(uint256)" for c in self.read.call_args_list), 7)
        for status in set(expected):
            self.assertEqual(
                [p["project_id"] for p in page(status=status)["projects"]],
                [str(6 - i) for i, s in enumerate(expected) if s == status],
            )
        first = page(status="completed", limit=1)
        self.assertEqual(first["next"], "4")
        second = page(status="completed", limit=1, before=first["next"])
        self.assertEqual(second["projects"][0]["project_id"], "2")
        self.assertIsNone(second["next"])
        self.milestones[1] = (6, 4)
        self.assertEqual(page()["projects"][0]["status"], "in_progress")
        self.milestones[7] = (6, 4)
        self.assertEqual(page()["projects"][0]["status"], "completed")

    def test_incomplete_milestones_do_not_report_completion(self):
        self.projects_by_id[6] = {**self.project, "milestone_count": 2}
        self.milestones = {1: (6, 4)}
        result = self.api.get(
            f"/api/projects/{CHAIN_ID}/{self.registry}",
            headers={"Authorization": f"Bearer {self.login(self.client_wallet)}"},
        )
        self.assertEqual(result.status_code, 502)

    def test_project_list_hides_titles_from_viewers_and_requires_auth(self):
        self.projects_by_id = {
            6: {**self.project, "accepted": True},
            5: {
                **self.project,
                "client": self.outsider.address,
                "accepted": True,
            },
            4: {**self.project, "accepted": True},
            3: {**self.project, "accepted": True},
            2: {**self.project, "accepted": True},
            1: {**self.project, "accepted": True},
        }
        self.add_profile(5, "Private title")
        self.assertEqual(self.api.get(f"/api/projects/{CHAIN_ID}/{self.registry}").status_code, 401)

        token = self.login(self.client_wallet)
        result = self.api.get(
            f"/api/projects/{CHAIN_ID}/{self.registry}",
            params={"role": "viewer"},
            headers={"Authorization": f"Bearer {token}"},
        )
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(result.json()["projects"][0]["project_id"], "5")
        self.assertEqual(result.json()["projects"][0]["name"], "")

        searched = self.api.get(
            f"/api/projects/{CHAIN_ID}/{self.registry}",
            params={"title": "Private"},
            headers={"Authorization": f"Bearer {token}"},
        )
        self.assertEqual(searched.status_code, 200, searched.text)
        self.assertEqual(searched.json()["projects"], [])

    def test_batch_profile_names_returns_only_participant_titles(self):
        self.projects_by_id = {
            6: {**self.project, "accepted": True},
            5: {**self.project, "client": self.outsider.address},
        }
        self.add_profile(6, "Visible title")
        self.add_profile(5, "Private title")
        token = self.login(self.client_wallet)
        result = self.api.post(
            f"/api/projects/{CHAIN_ID}/{self.registry}/profiles/batch",
            json={"project_ids": [6, 5]},
            headers={"Authorization": f"Bearer {token}"},
        )
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(result.json()["profiles"], [{"project_id": "6", "name": "Visible title"}])
