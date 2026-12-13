import json
import unittest
from io import BytesIO
from unittest.mock import patch
from urllib.error import HTTPError

from fastapi import HTTPException

from app.utils.chain import LogRangeLimit, TransientRPCError, rpc_call


class LogRpcTest(unittest.TestCase):
    def test_range_error_in_success_and_http_error_bodies(self):
        message = "You can make eth_getLogs requests with up to a 10 block range."
        payload = json.dumps({"error": {"code": -32600, "message": message}}).encode()
        with patch("urllib.request.urlopen") as request:
            request.return_value = BytesIO(payload)
            with self.assertRaises(LogRangeLimit) as error:
                rpc_call("eth_getLogs", [])
            self.assertEqual(error.exception.blocks, 10)
            request.side_effect = HTTPError("test", 400, "bad request", {}, BytesIO(payload))
            with self.assertRaises(LogRangeLimit) as error:
                rpc_call("eth_getLogs", [])
            self.assertEqual(error.exception.blocks, 10)
            self.assertNotIn(message, error.exception.detail)

    def test_pruned_history_is_not_a_range_or_transient_error(self):
        payload = b'{"error":{"code":4444,"message":"pruned history unavailable"}}'
        with (
            patch("urllib.request.urlopen", return_value=BytesIO(payload)),
            self.assertRaises(HTTPException) as error,
        ):
            rpc_call("eth_getLogs", [])
        self.assertIs(type(error.exception), HTTPException)

    def test_http_throttling_and_timeout(self):
        for exc in [HTTPError("test", 429, "rate limit", {}, BytesIO()), TimeoutError()]:
            with (
                patch("urllib.request.urlopen", side_effect=exc),
                self.assertRaises(TransientRPCError),
            ):
                rpc_call("eth_getLogs", [])
