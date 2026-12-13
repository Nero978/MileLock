from functools import cache
from urllib.parse import urlsplit

from eth_utils import to_checksum_address
from pydantic import AnyHttpUrl, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_ignore_empty=True, extra="ignore")

    mysql_host: str = ""
    mysql_port: int = 3306
    mysql_database: str = "milelock"
    mysql_user: str = "milelock"
    mysql_password: SecretStr = SecretStr("")
    auth_origin: AnyHttpUrl = AnyHttpUrl("http://localhost:5173")
    auth_jwt_secret: SecretStr = SecretStr("")
    resend_api_key: SecretStr = SecretStr("")
    resend_from_email: str = ""
    chain_id: int = 11155111
    chain_rpc_url: str = "https://ethereum-sepolia-rpc.publicnode.com"

    timeline_start_blocks: dict[str, int] = {}

    @field_validator("timeline_start_blocks")
    @classmethod
    def validate_start_blocks(cls, blocks: dict[str, int]) -> dict[str, int]:
        if any(block < 0 for block in blocks.values()):
            raise ValueError("Timeline deployment blocks must be nonnegative")
        return {to_checksum_address(registry): block for registry, block in blocks.items()}

    @field_validator("auth_origin")
    @classmethod
    def validate_origin(cls, value: AnyHttpUrl) -> AnyHttpUrl:
        parts = urlsplit(str(value))
        if (
            parts.username
            or parts.password
            or parts.path not in ("", "/")
            or parts.query
            or parts.fragment
        ):
            raise ValueError("AUTH_ORIGIN must be a URL origin without credentials, path, or query")
        return value

    @property
    def origin(self) -> str:
        return str(self.auth_origin).rstrip("/")

    @property
    def jwt_key(self) -> str | None:
        key = self.auth_jwt_secret.get_secret_value()
        return key if len(key.encode()) >= 32 else None

    def database_url(self) -> URL:
        if not self.mysql_host:
            raise ValueError("Set MYSQL_HOST and the MySQL credentials")
        return URL.create(
            "mysql+pymysql",
            username=self.mysql_user,
            password=self.mysql_password.get_secret_value(),
            host=self.mysql_host,
            port=self.mysql_port,
            database=self.mysql_database,
            query={"charset": "utf8mb4"},
        )


@cache
def get_settings() -> Settings:
    return Settings()
