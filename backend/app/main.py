import os

import pymysql
from fastapi import FastAPI, HTTPException

app = FastAPI(title="MileLock API", version="0.1.0")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"service": "milelock-api", "status": "ok"}


@app.get("/api/ready")
def readiness() -> dict[str, str]:
    host = os.getenv("MYSQL_HOST")
    if not host:
        return {"status": "ok", "database": "not configured"}

    try:
        with pymysql.connect(
            host=host,
            port=int(os.getenv("MYSQL_PORT", "3306")),
            database=os.getenv("MYSQL_DATABASE", "milelock"),
            user=os.getenv("MYSQL_USER", "milelock"),
            password=os.getenv("MYSQL_PASSWORD", ""),
            connect_timeout=3,
            read_timeout=3,
            write_timeout=3,
        ) as connection:
            connection.ping(reconnect=False)
    except (ValueError, pymysql.MySQLError):
        raise HTTPException(status_code=503, detail="MySQL unavailable") from None

    return {"status": "ok", "database": "connected"}
