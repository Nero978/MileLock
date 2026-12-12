import json
from http.client import HTTPException as HTTPError
from http.client import HTTPSConnection

from fastapi import HTTPException

from app.core.config import Settings


def send_code(email: str, code: str, settings: Settings) -> None:
    key = settings.resend_api_key.get_secret_value()
    if not key or not settings.resend_from_email:
        raise HTTPException(503, "Email service unavailable")
    client = HTTPSConnection("api.resend.com", timeout=8)
    try:
        client.request(
            "POST",
            "/emails",
            body=json.dumps(
                {
                    "from": settings.resend_from_email,
                    "to": [email],
                    "subject": "MileLock verification code",
                    "text": f"Your MileLock verification code is {code}. It expires in 5 minutes. "
                    "Do not share it. If you did not request this code, ignore this message.",
                }
            ),
            headers={
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
                "User-Agent": "MileLock/1.0",
            },
        )
        result = client.getresponse()
        if not 200 <= result.status < 300:
            raise HTTPException(502, "Email delivery failed")
    except (OSError, HTTPError, ValueError):
        raise HTTPException(502, "Email delivery failed") from None
    finally:
        client.close()
