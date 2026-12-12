from functools import cache

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

from app.core.config import get_settings


@cache
def get_engine() -> Engine:
    return create_engine(
        get_settings().database_url(),
        pool_pre_ping=True,
        connect_args={"connect_timeout": 10, "read_timeout": 15, "write_timeout": 15},
    )
