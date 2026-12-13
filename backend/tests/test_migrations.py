import unittest
from pathlib import Path

from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect, text

from app import models  # noqa: F401 -- load all table definitions
from app.db.base import metadata

AUTH_TABLES = {"users", "wallet_challenges", "auth_sessions"}
LATER_REVISIONS = (
    "0004_project_profiles",
    "0005_content_versions",
    "0006_profile_email",
    "0007_term_bindings",
    "0008_activity_bindings",
    "0009_project_event_index",
    "0010_timeline_sync",
    "0011_fund_entries",
)


class LegacySessionMigrationTest(unittest.TestCase):
    def setUp(self):
        config = Config()
        config.set_main_option(
            "script_location", str(Path(__file__).resolve().parents[1] / "alembic")
        )
        self.scripts = ScriptDirectory.from_config(config)
        self.engine = create_engine("sqlite://")
        self.addCleanup(self.engine.dispose)
        self.connection = self.enterContext(self.engine.begin())
        self.context = MigrationContext.configure(self.connection)
        self.enterContext(Operations.context(self.context))
        self.cleanup = self.scripts.get_revision("0003_remove_wallet_sessions").module

    def tables(self):
        return set(inspect(self.connection).get_table_names())

    def assert_auth_schema(self):
        self.assertEqual(self.tables(), AUTH_TABLES)

    def upgrade_content_tables(self):
        for name in LATER_REVISIONS:
            self.scripts.get_revision(name).module.upgrade()

    def assert_current_schema(self):
        self.assertEqual(
            self.tables(),
            AUTH_TABLES
            | {
                "project_profiles",
                "content_versions",
                "email_verifications",
                "term_bindings",
                "activity_bindings",
                "event_index_cursors",
                "project_events",
                "fund_entries",
            },
        )
        self.assertEqual(compare_metadata(self.context, metadata), [])

    def test_fresh_database_upgrades_to_current_models(self):
        for revision in reversed(list(self.scripts.walk_revisions())):
            revision.module.upgrade()
        self.assert_current_schema()

    def test_content_tables_downgrade_cleanly(self):
        for revision in reversed(list(self.scripts.walk_revisions())):
            revision.module.upgrade()
        for name in reversed(LATER_REVISIONS):
            self.scripts.get_revision(name).module.downgrade()
        self.assert_auth_schema()

    def test_removes_legacy_sessions_preserves_jwt_data_and_supports_rollback(self):
        self.scripts.get_revision("0001_wallet_auth").module.upgrade()
        self.scripts.get_revision("0002_jwt_user_accounts").module.upgrade()
        statements = [
            "INSERT INTO wallet_sessions VALUES ('legacy-token-hash', '0x123', 9999999999)",
            "INSERT INTO wallet_challenges VALUES ('nonce', '0x123', 'message', 9999999999)",
            "INSERT INTO users VALUES (1, '0x123', 'Alice', NULL, 1, 1)",
            "INSERT INTO auth_sessions VALUES ('session', 1, 'refresh-hash', 9999999999)",
        ]
        for statement in statements:
            self.connection.execute(text(statement))
        active_tables = ["users", "wallet_challenges", "auth_sessions"]
        before = {
            name: self.connection.execute(text(f"SELECT * FROM {name}")).all()
            for name in active_tables
        }

        self.cleanup.upgrade()
        self.assert_auth_schema()
        self.upgrade_content_tables()
        self.assert_current_schema()
        for name, rows in before.items():
            if name == "users":
                rows = [(*row, None, None) for row in rows]
            self.assertEqual(self.connection.execute(text(f"SELECT * FROM {name}")).all(), rows)

        for name in reversed(LATER_REVISIONS):
            self.scripts.get_revision(name).module.downgrade()
        self.assert_auth_schema()
        self.cleanup.downgrade()
        schema = inspect(self.connection)
        self.assertEqual(
            [column["name"] for column in schema.get_columns("wallet_sessions")],
            ["token_hash", "address", "expires_at"],
        )
        self.assertEqual(
            schema.get_pk_constraint("wallet_sessions")["constrained_columns"], ["token_hash"]
        )
        self.assertEqual(
            schema.get_indexes("wallet_sessions")[0]["name"], "ix_wallet_sessions_expires_at"
        )
        self.assertEqual(self.connection.scalar(text("SELECT COUNT(*) FROM wallet_sessions")), 0)
        self.cleanup.upgrade()
        self.assert_auth_schema()
        self.upgrade_content_tables()
        self.assert_current_schema()
