import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.pool import StaticPool

from app.core.config import Settings
from app.db.base import metadata
from app.main import create_app


class SystemRoutesTest(unittest.TestCase):
    def setUp(self):
        self.client = self.enterContext(TestClient(create_app()))

    def test_health_does_not_require_database_or_origin(self):
        with patch("app.routes.system.service.get_engine") as engine:
            result = self.client.get("/api/health")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json(), {"service": "milelock-api", "status": "ok"})
        engine.assert_not_called()

    def test_readiness_without_database_configuration(self):
        settings = Settings(_env_file=None, mysql_host="")
        with patch("app.routes.system.service.get_settings", return_value=settings):
            result = self.client.get("/api/ready")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json(), {"status": "ok", "database": "not configured"})

    def test_readiness_checks_signing_key_and_schema(self):
        settings = Settings(_env_file=None, mysql_host="database", auth_jwt_secret="")
        with patch("app.routes.system.service.get_settings", return_value=settings):
            result = self.client.get("/api/ready")
        self.assertEqual(result.status_code, 503)
        self.assertEqual(result.json(), {"detail": "JWT signing key unavailable"})

        engine = create_engine(
            "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
        )
        self.addCleanup(engine.dispose)
        metadata.create_all(engine)
        settings = Settings(_env_file=None, mysql_host="database", auth_jwt_secret="a" * 32)
        with (
            patch("app.routes.system.service.get_settings", return_value=settings),
            patch("app.routes.system.service.get_engine", return_value=engine),
        ):
            result = self.client.get("/api/ready")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json(), {"status": "ok", "database": "connected"})

        with (
            patch("app.routes.system.service.get_settings", return_value=settings),
            patch("app.routes.system.service.get_engine", side_effect=SQLAlchemyError),
        ):
            result = self.client.get("/api/ready")
        self.assertEqual(result.status_code, 503)
