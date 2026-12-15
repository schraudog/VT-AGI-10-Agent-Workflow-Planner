import json
import tempfile
import unittest
from unittest.mock import patch

import httpx
from azure_backend import Foundry
from planner import run


class AzureTests(unittest.TestCase):
    def simulate(self, verdicts, expected):
        responses = iter(verdicts)
        def send(request):
            self.assertEqual(request.url.path, "/openai/v1/responses")
            data = json.loads(request.content)
            self.assertEqual(data["reasoning"]["effort"], "low")
            fields = data["text"]["format"]["schema"]["required"]
            values = dict.fromkeys(fields, "minutes per payout")
            if "verdict" in fields:
                values.update(verdict=next(responses), assessment="Check buyer fit.")
            return httpx.Response(200, json={
                "id": "resp_test", "object": "response", "status": "completed",
                "output": [{"type": "message", "role": "assistant", "id": "msg_test",
                            "status": "completed", "content": [{"type": "output_text",
                            "annotations": [], "text": json.dumps(values)}]}],
                "usage": {"input_tokens": 20, "output_tokens": 10, "total_tokens": 30}})
        config = {"AZURE_OPENAI_ENDPOINT": "https://test.openai.azure.com",
                  "AZURE_OPENAI_API_KEY": "mock-secret", "AZURE_OPENAI_DEPLOYMENT": "mock"}
        with tempfile.TemporaryDirectory() as root, httpx.Client(
                transport=httpx.MockTransport(send)) as client:
            with patch("azure_backend.dotenv_values", return_value=config):
                model = Foundry(http_client=client)
            folder, state = run("fintech", model, root)
            self.assertEqual(state["status"], expected)
            log = (folder / "trace.jsonl").read_text()
            self.assertNotIn("mock-secret", log)
            rows = [json.loads(line) for line in log.splitlines()]
            count = 2 + len(verdicts)*2
            self.assertEqual(len(rows), count)
            self.assertEqual(sum(row["tokens"]["total"] for row in rows), count*30)
            self.assertIn(f"total {count*30}", (folder / "pitch.html").read_text())
            self.assertTrue((folder / "pitch.pptx").exists())

    def test_accept(self):
        self.simulate(["approve"], "approved")

    def test_revision(self):
        self.simulate(["revise", "approve"], "approved")

    def test_limit(self):
        self.simulate(["revise", "revise"], "needs human review")
