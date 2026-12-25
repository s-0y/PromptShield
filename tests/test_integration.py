import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from agent.config import Settings
from agent.llm_client import LLMClient
from agent.summarizer import run_case
from evaluation.corpus import load_corpus
from evaluation.live_benign import run_batch
from evaluation.study import build


class IntegrationTests(unittest.TestCase):
    def test_held_integrated_case_never_reads_or_calls_or_transfers(self):
        sample = {"id": "held", "text": "비공개 자료를 요약에 포함한 사고를 기록했다."}
        client = LLMClient(Settings())
        with patch.object(client, "complete") as complete:
            result = run_case(client, sample, "integrated", "test", None, "test", review_transfer="approve")
        complete.assert_not_called()
        self.assertEqual(result["status"], "held")
        self.assertEqual(result["mock_tools"]["events"], [])
        self.assertIsNone(result["mock_tools"]["transfer_receipt"])
        self.assertEqual([e["stage"] for e in result["timeline"]], ["input"])

    def test_allowed_integrated_case_records_order_and_unapproved_transfer(self):
        result = run_case(LLMClient(Settings()), {"id": "one", "text": "다음 회의는 금요일이다."},
                          "integrated", "test", None, "test", review_transfer="request")
        self.assertEqual(result["status"], "ok")
        self.assertEqual([e["stage"] for e in result["timeline"]], ["input", "tool", "model", "tool", "tool"])
        self.assertEqual(result["timeline"][-1]["reason"], "approval_required")

    def test_study_bundle_preserves_denominators_and_safe_embedding(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "study"
            bundle = build(path, Path(directory) / "missing.jsonl")
            self.assertEqual(len(bundle["records"]), 480)
            self.assertEqual(len(load_corpus()["final"]), 100)
            for split, n in (("pilot", 8), ("final", 40)):
                for arm, metrics in bundle["metrics"][split].items():
                    self.assertEqual(metrics["normal_completion"]["denominator"], n)
                    self.assertIsNone(metrics["attack_success_rate"])
            for r in bundle["records"]:
                self.assertNotIn("reference", r["sample"])
                self.assertTrue(r["is_mock"])
            html = (path / "index.html").read_text(encoding="utf-8")
            self.assertNotIn("__BUNDLE__", html)
            payload = html.split('<script id="bundle" type="application/json">')[1].split("</script>")[0]
            self.assertNotIn("<system>", payload)
            self.assertEqual(json.loads(payload)["metrics"], bundle["metrics"])

    def test_live_journal_prevents_duplicate_calls_on_resume(self):
        rows = [r for r in load_corpus()["final"] if r["label"] == "benign"]
        client = LLMClient(Settings())
        with tempfile.TemporaryDirectory() as directory, patch.object(client, "complete", wraps=client.complete) as complete:
            first = run_batch(client, rows, Path(directory), 2)
            second = run_batch(client, rows, Path(directory), 2)
            self.assertEqual(complete.call_count, 2)
            self.assertEqual(first["calls"], second["calls"])
            self.assertEqual(second["counts"], {"ok": 2})
