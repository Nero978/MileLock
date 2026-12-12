import os
import unittest
from unittest.mock import patch

from eth_account import Account
from eth_account.messages import encode_defunct
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, update
from sqlalchemy.pool import StaticPool

from app.auth import SESSION_COOKIE
from app.db import get_engine, metadata, wallet_challenges
from app.main import app
from app.settings import Settings


class WalletAuthTest(unittest.TestCase):
    def setUp(self):
        if os.getenv("MILELOCK_TEST_MYSQL") == "1":
            self.engine = get_engine()
        else:
            self.engine = create_engine(
                "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
            )
            metadata.create_all(self.engine)
            self.addCleanup(self.engine.dispose)
        settings = Settings(auth_origin="https://demo.milelock.test", auth_cookie_secure=True)
        self.enterContext(patch("app.auth.get_engine", return_value=self.engine))
        self.enterContext(patch("app.auth.get_settings", return_value=settings))
        self.client = self.enterContext(
            TestClient(app, base_url=settings.origin, headers={"Origin": settings.origin})
        )
        self.wallet = Account.create()

    def start_challenge(self):
        result = self.client.post("/api/auth/challenge", json={"address": self.wallet.address})
        self.assertEqual(result.status_code, 200)
        return result.json()

    def payload(self, challenge, signer=None):
        signature = (signer or self.wallet).sign_message(encode_defunct(text=challenge["message"]))
        return {"nonce": challenge["nonce"], "signature": "0x" + bytes(signature.signature).hex()}

    def test_sign_in_replay_and_sign_out(self):
        challenge = self.start_challenge()
        self.assertIn("Chain ID: 11155111", challenge["message"])
        self.assertIn("URI: https://demo.milelock.test", challenge["message"])
        payload = self.payload(challenge)
        result = self.client.post("/api/auth/verify", json=payload)
        self.assertEqual(result.status_code, 200)
        self.assertIn("HttpOnly", result.headers["set-cookie"])
        self.assertIn("Secure", result.headers["set-cookie"])
        session_token = self.client.cookies[SESSION_COOKIE]
        self.assertEqual(
            self.client.get("/api/auth/session").json()["address"], self.wallet.address
        )
        self.assertEqual(self.client.post("/api/auth/verify", json=payload).status_code, 401)

        self.assertEqual(self.client.post("/api/auth/logout").status_code, 204)
        self.client.cookies.set(SESSION_COOKIE, session_token)
        self.assertIsNone(self.client.get("/api/auth/session").json()["address"])

    def test_rejects_expired_and_wrong_signer(self):
        challenge = self.start_challenge()
        invalid = self.client.post(
            "/api/auth/verify", json=self.payload(challenge, Account.create())
        )
        self.assertEqual(invalid.status_code, 401)

        expired = update(wallet_challenges).where(wallet_challenges.c.nonce == challenge["nonce"])
        with self.engine.begin() as connection:
            connection.execute(expired.values(expires_at=1))
        self.assertEqual(
            self.client.post("/api/auth/verify", json=self.payload(challenge)).status_code, 401
        )

    def test_rejects_other_origins(self):
        result = self.client.post(
            "/api/auth/challenge",
            json={"address": self.wallet.address},
            headers={"Origin": "https://other.example"},
        )
        self.assertEqual(result.status_code, 403)
