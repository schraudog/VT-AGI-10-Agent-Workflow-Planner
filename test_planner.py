import io
import json
import tempfile
import unittest
from unittest.mock import patch
from planner import run, retrieve


class PlannerTests(unittest.TestCase):
    def test_retrieval(self):
        for domain in ("healthtech", "fintech", "manufacturing", "climate"):
            self.assertIn(domain, retrieve(domain)["tags"])
        self.assertEqual(retrieve("xyz")["tags"], "general")

    def test_feedback(self):
        with tempfile.TemporaryDirectory() as root:
            folder, s = run("fintech", root=root)
            events = [json.loads(line) for line in (folder / "trace.jsonl").read_text().splitlines()]
            self.assertEqual([e["step"] for e in events],
                             ["Research","Funding","Pitch","ResearchReview","Pitch","ResearchReview"])
            self.assertEqual(s["status"], "approved")
            self.assertIn(s["research"]["metric"], s["slides"]["Pilot evidence"])
            self.assertIn(s["funding"]["lead"], (folder / "pitch.html").read_text())

    def test_model_contract(self):
        def respond(req, timeout):
            prompt = json.loads(req.data)["prompt"]
            sample = json.loads(prompt.split("and hints: ")[1].split("\nInput:")[0])
            if "Pilot evidence" in sample:
                sample["Pilot evidence"] = "Compare minutes per payout before and after."
            return io.BytesIO(json.dumps({"response": json.dumps(sample)}).encode())
        with tempfile.TemporaryDirectory() as root, patch("urllib.request.urlopen", respond):
            _, s = run("fintech", "mock", root)
            self.assertEqual((s["status"], s["version"]), ("approved", 1))

    def test_blank(self):
        with self.assertRaises(ValueError):
            run("  ")

    def test_powerpoint(self):
        from pptx import Presentation
        with tempfile.TemporaryDirectory() as root:
            for domain in ("manufacturing", "healthtech"):
                folder, state = run(domain, root=root)
                deck = Presentation(folder / "pitch.pptx")
                self.assertEqual(len(deck.slides), 12)
                self.assertEqual([slide.notes_slide.notes_text_frame.text
                                  for slide in deck.slides], list(state["slides"].values()))
