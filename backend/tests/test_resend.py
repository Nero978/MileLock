import json
import unittest
from unittest.mock import patch

from fastapi import HTTPException

from app.core.config import Settings
from app.utils.resend import send_code


class ResendTest(unittest.TestCase):
    @patch("app.utils.resend.HTTPSConnection")
    def test_delivery_and_provider_errors(self, https):
        settings = Settings(
            _env_file=None,
            resend_api_key="test-key",
            resend_from_email="MileLock <test@example.test>",
        )
        client = https.return_value
        client.getresponse.return_value.status = 200
        send_code("alice@example.test", "012345", settings)
        request = client.request.call_args
        self.assertEqual(request.args, ("POST", "/emails"))
        body = json.loads(request.kwargs["body"])
        self.assertEqual(body["to"], ["alice@example.test"])
        self.assertIn("012345", body["text"])
        self.assertNotIn("test-key", request.kwargs["body"])
        client.getresponse.return_value.status = 403
        with self.assertRaises(HTTPException) as failure:
            send_code("alice@example.test", "123456", settings)
        self.assertEqual(failure.exception.status_code, 502)
        self.assertNotIn("test-key", str(failure.exception))

    @patch("app.utils.resend.HTTPSConnection")
    def test_no_connection_without_configuration(self, https):
        settings = Settings(_env_file=None, resend_api_key="", resend_from_email="")
        with self.assertRaises(HTTPException) as failure:
            send_code("alice@example.test", "123456", settings)
        self.assertEqual(failure.exception.status_code, 503)
        https.assert_not_called()
