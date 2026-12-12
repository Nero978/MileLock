from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool

from alembic import context
from app import models  # noqa: F401 -- register all tables for autogenerate
from app.core.config import get_settings
from app.db.base import metadata

url = get_settings().database_url()

if context.is_offline_mode():
    context.configure(url=url, target_metadata=metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = create_engine(url, poolclass=NullPool, connect_args={"connect_timeout": 5})
    with engine.connect() as connection:
        locked = connection.exec_driver_sql(
            "SELECT GET_LOCK(CONCAT('milelock_schema_', LEFT(SHA2(DATABASE(), 256), 32)), 30)"
        ).scalar()
        if locked != 1:
            raise RuntimeError("Could not acquire the MileLock database migration lock")
        connection.commit()
        try:
            context.configure(connection=connection, target_metadata=metadata)
            with context.begin_transaction():
                context.run_migrations()
        finally:
            connection.exec_driver_sql(
                "SELECT RELEASE_LOCK(CONCAT('milelock_schema_', LEFT(SHA2(DATABASE(), 256), 32)))"
            )
