import os
import secrets
import time
import unittest
from unittest.mock import patch

import jwt
from eth_account import Account
from eth_account.messages import encode_defunct
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select, update
from sqlalchemy.pool import StaticPool

from app.core.config import Settings
from app.db.base import metadata
from app.db.session import get_engine
from app.main import app
from app.models import users, wallet_challenges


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
        self.secret = secrets.token_hex(32)
        settings = Settings(auth_origin="https://demo.milelock.test", auth_jwt_secret=self.secret)
        self.enterContext(patch("app.routes.profile.get_settings", return_value=settings))
        self.enterContext(patch("app.routes.auth.service.get_engine", return_value=self.engine))
        self.enterContext(patch("app.routes.auth.service.get_settings", return_value=settings))
        self.enterContext(patch("app.routes.auth.dependencies.get_settings", return_value=settings))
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

    def login(self):
        challenge = self.start_challenge()
        result = self.client.post("/api/auth/verify", json=self.payload(challenge))
        self.assertEqual(result.status_code, 200, result.text)
        return result.json()

    def claims(self, token):
        return jwt.decode(
            token, self.secret, algorithms=["HS256"], audience="https://demo.milelock.test"
        )

    def session(self, access):
        return self.client.get(
            "/api/auth/session", headers={"Authorization": f"Bearer {access}"}
        ).json()

    def test_participant_search(self):
        path = "/api/users/search"
        self.assertEqual(self.client.post(path, json={"query": "Alex"}).status_code, 401)
        session = self.login()
        headers = {"Authorization": "Bearer " + session["access_token"]}
        address = Account.create().address
        nickname = "Alex" + secrets.token_hex(6)
        email = secrets.token_hex(8) + "@example.test"
        with self.engine.begin() as connection:
            connection.execute(
                users.insert().values(
                    nickname=nickname,
                    wallet_address=address,
                    email=email,
                    email_normalized=email,
                    email_verified_at=1,
                    created_at=1,
                    updated_at=1,
                )
            )

        def search(query):
            result = self.client.post(path, headers=headers, json={"query": query})
            self.assertEqual(result.status_code, 200)
            self.assertEqual(result.headers["cache-control"], "no-store")
            return result.json()

        expected = [{"nickname": nickname, "wallet_address": address}]
        for query in [nickname[1:].upper(), address[:16].lower(), " " + email.upper() + " "]:
            self.assertEqual(search(query), expected)
        for query in [" ", "%%", "__", email[:-2], self.wallet.address]:
            self.assertEqual(search(query), [])

    def test_registers_once_and_returns_profile(self):
        challenge = self.start_challenge()
        self.assertIn("Chain ID: 11155111", challenge["message"])
        self.assertIn("URI: https://demo.milelock.test", challenge["message"])
        payload = self.payload(challenge)
        result = self.client.post("/api/auth/verify", json=payload)
        self.assertEqual(result.status_code, 200, result.text)
        first = result.json()
        self.assertNotIn("set-cookie", result.headers)
        self.assertEqual(first["user"]["wallet_address"], self.wallet.address)
        self.assertTrue(first["user"]["nickname"])
        self.assertIsNone(first["user"]["email"])
        self.assertEqual(self.session(first["access_token"])["user"], first["user"])
        self.assertEqual(self.client.post("/api/auth/verify", json=payload).status_code, 401)
        self.assertEqual(self.login()["user"]["id"], first["user"]["id"])
        with self.engine.connect() as connection:
            count = connection.scalar(
                select(func.count())
                .select_from(users)
                .where(users.c.wallet_address == self.wallet.address)
            )
        self.assertEqual(count, 1)

    def test_token_lifetimes_rotation_replay_and_revocation(self):
        pair = self.login()
        access = self.claims(pair["access_token"])
        refresh = self.claims(pair["refresh_token"])
        self.assertEqual(access["exp"] - access["iat"], 10 * 60)
        self.assertEqual(refresh["exp"] - refresh["iat"], 7 * 24 * 60 * 60)
        self.assertIsNone(self.session(pair["refresh_token"])["user"])
        expired = jwt.encode(
            {**access, "exp": int(time.time()) - 1}, self.secret, algorithm="HS256"
        )
        self.assertIsNone(self.session(expired)["user"])
        legacy = jwt.encode(
            {key: value for key, value in access.items() if key != "ver"},
            self.secret,
            algorithm="HS256",
        )
        self.assertIsNone(self.session(legacy)["user"])
        long_lived = jwt.encode(
            {**access, "exp": access["iat"] + 12 * 60 * 60}, self.secret, algorithm="HS256"
        )
        self.assertIsNone(self.session(long_lived)["user"])
        tampered = jwt.encode(access, secrets.token_hex(32), algorithm="HS256")
        self.assertIsNone(self.session(tampered)["user"])

        old_refresh = {"refresh_token": pair["refresh_token"]}
        result = self.client.post("/api/auth/refresh", json=old_refresh)
        self.assertEqual(result.status_code, 200, result.text)
        rotated = result.json()
        self.assertNotEqual(rotated["refresh_token"], pair["refresh_token"])
        self.assertEqual(self.claims(rotated["refresh_token"])["exp"], refresh["exp"])
        self.assertEqual(self.client.post("/api/auth/refresh", json=old_refresh).status_code, 401)

        new_refresh = {"refresh_token": rotated["refresh_token"]}
        self.assertEqual(self.client.post("/api/auth/logout", json=new_refresh).status_code, 204)
        self.assertEqual(self.session(rotated["access_token"])["user"], rotated["user"])
        self.assertEqual(self.client.post("/api/auth/refresh", json=new_refresh).status_code, 401)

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

    def test_profile_and_verified_email(self):
        session = self.login()
        headers = {"Authorization": "Bearer " + session["access_token"]}
        base = "/api/users/me"
        self.assertEqual(self.client.patch(base, json={"nickname": "abc"}).status_code, 401)
        self.assertEqual(
            self.client.patch(base, json={"nickname": " x "}, headers=headers).status_code, 422
        )
        result = self.client.patch(base, json={"nickname": " Alice "}, headers=headers)
        self.assertEqual(result.json()["nickname"], "Alice")
        email = secrets.token_hex(8) + "@example.test"
        send = self.enterContext(patch("app.routes.profile.send_code"))

        def post(action, **body):
            return self.client.post(base + "/email/" + action, headers=headers, json=body)

        self.assertEqual(post("code", email="bad").status_code, 422)
        self.assertIsNone(post("code", email=email.upper()).json()["message"])
        code = send.call_args.args[1]
        self.assertEqual(post("code", email=email).status_code, 429)
        self.assertEqual(post("verify", email="other@example.test", code=code).status_code, 400)
        result = post("verify", email=email, code=code)
        self.assertEqual(result.json()["email"], email)
        self.assertTrue(self.session(session["access_token"])["user"]["email_verified_at"])
        self.assertEqual(post("verify", email=email, code=code).status_code, 400)
        with patch("app.routes.profile.time.time", return_value=time.time() + 65):
            new = "new" + email
            message = post("code", email=new).json()["message"]
            self.assertIn(new, message)
            code = send.call_args.args[1]
            self.assertEqual(post("verify", email=new, code=code).status_code, 403)
            signature = self.wallet.sign_message(encode_defunct(text=message)).signature
            result = post("verify", email=new, code=code, signature="0x" + bytes(signature).hex())
            self.assertEqual(result.json()["email"], new)

    def test_email_attempts_and_expiry(self):
        session = self.login()
        headers = {"Authorization": "Bearer " + session["access_token"]}
        email = secrets.token_hex(8) + "@example.test"
        send = self.enterContext(patch("app.routes.profile.send_code"))

        def post(action, **body):
            return self.client.post(
                "/api/users/me/email/" + action, headers=headers, json={"email": email, **body}
            )

        post("code")
        code = send.call_args.args[1]
        for _ in range(5):
            self.assertEqual(
                post("verify", code="000000" if code != "000000" else "111111").status_code, 400
            )
        self.assertEqual(post("verify", code=code).status_code, 400)
        now = time.time()
        with patch("app.routes.profile.time.time", return_value=now + 65):
            post("code")
        with patch("app.routes.profile.time.time", return_value=now + 370):
            self.assertEqual(post("verify", code=send.call_args.args[1]).status_code, 400)

    def test_unverified_email_is_private_and_verified_email_is_unique(self):
        session = self.login()
        headers = {"Authorization": "Bearer " + session["access_token"]}
        email = secrets.token_hex(8) + "@example.test"
        address = Account.create().address
        with self.engine.begin() as connection:
            connection.execute(
                users.insert().values(
                    nickname="Legacy",
                    wallet_address=address,
                    email=email,
                    created_at=1,
                    updated_at=1,
                )
            )
        result = self.client.post("/api/users/search", json={"query": email}, headers=headers)
        self.assertEqual(result.json(), [])
        with self.engine.begin() as connection:
            connection.execute(
                users.update()
                .where(users.c.wallet_address == address)
                .values(email_normalized=email, email_verified_at=1)
            )
        with patch("app.routes.profile.send_code") as send:
            self.client.post("/api/users/me/email/code", headers=headers, json={"email": email})
            result = self.client.post(
                "/api/users/me/email/verify",
                headers=headers,
                json={"email": email.upper(), "code": send.call_args.args[1]},
            )
            self.assertEqual(result.status_code, 409)
        self.assertIsNone(self.session(session["access_token"])["user"]["email"])
