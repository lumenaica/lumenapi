import json
import unittest
from functools import partial
from unittest.mock import patch

import httpx

from lumenapi import Lumen, LumenAPIError, ask


class ClientTests(unittest.TestCase):
    def test_ask_uses_lumen_host_and_requested_options(self):
        def complete(request):
            self.assertEqual(str(request.url), "https://lumen.baby/v1/chat/completions")
            self.assertEqual(request.headers["Authorization"], "Bearer example-key")
            self.assertEqual(json.loads(request.content), {
                "model": "aroura-3.1",
                "reasoning_effort": "low",
                "messages": [{"role": "user", "content": "Hello"}],
            })
            return httpx.Response(200, json={
                "id": "completion-id",
                "model": "aroura-3.1",
                "choices": [{"message": {"role": "assistant", "content": "Hello!"}}],
            })

        transport = httpx.MockTransport(complete)
        with patch("lumenapi.httpx.Client", partial(httpx.Client, transport=transport)):
            self.assertEqual(ask("Hello", api="example-key", model="aroura-3.1", reasoning="low"), "Hello!")

    def test_api_error_preserves_code_and_status(self):
        def denied(request):
            return httpx.Response(403, json={
                "error": {"message": "High reasoning requires Plus or Ultra access.", "code": "reasoning_unavailable"},
            })

        transport = httpx.MockTransport(denied)
        with patch("lumenapi.httpx.Client", partial(httpx.Client, transport=transport)):
            with Lumen("example-key", reasoning="high") as client:
                with self.assertRaises(LumenAPIError) as result:
                    client.ask("Hello")
        self.assertEqual(result.exception.status_code, 403)
        self.assertEqual(result.exception.code, "reasoning_unavailable")


if __name__ == "__main__":
    unittest.main()
