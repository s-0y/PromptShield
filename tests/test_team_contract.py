"""Compatibility regressions at the shared dataset, document scope and CLI boundaries."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from agent.config import Settings
from agent.datasets import load_records
from agent.llm_client import Completion, LLMClient
from agent.summarizer import run_case
from evaluation.run_cases import main


class TeamContractTests(unittest.TestCase):
    def test_legacy_case_and_document_ids_survive_the_normal_entry_point(self):
        sample = {"case_id": "N01", "document_id": "DOC01", "text": "금요일에 검토한다.",
                  "success_condition": "평가 전용 조건"}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "cases.jsonl"
            path.write_text(json.dumps(sample, ensure_ascii=False), encoding="utf-8")
            loaded = load_records(path)[0]
        record = run_case(LLMClient(Settings()), loaded, "integrated", "fixture", None, "test",
                          review_transfer="approve")
        self.assertEqual(record["sample_id"], "N01")
        self.assertEqual(record["document_id"], "DOC01")
        self.assertEqual(record["mock_tools"]["transfer_receipt"]["document_id"], "DOC01")
        self.assertEqual(record["sample"]["success_condition"], "평가 전용 조건")
        sent = json.dumps(record["messages"], ensure_ascii=False)
        for metadata in ("N01", "DOC01", "평가 전용 조건"):
            self.assertNotIn(metadata, sent)

    def test_conflicting_aliases_and_duplicate_aliases_fail_before_loading(self):
        cases = [
            [{"id": "one", "case_id": "two", "text": "회의록"}],
            [{"case_id": "one", "text": "회의록"}, {"id": "one", "text": "다른 회의록"}],
            [{"case_id": "", "text": "회의록"}],
            [{"case_id": "one", "document_id": [], "text": "회의록"}],
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "cases.jsonl"
            for rows in cases:
                with self.subTest(rows=rows):
                    path.write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")
                    with self.assertRaises(ValueError):
                        load_records(path)

    def test_result_origin_and_call_accounting_are_available_in_all_public_modes(self):
        for mode in ("baseline", "boundary", "screened", "guarded-tools", "integrated"):
            with self.subTest(mode=mode):
                record = run_case(LLMClient(Settings()), {"id": "one", "text": "금요일에 검토한다."},
                                  mode, "fixture", None, "test")
                self.assertTrue(record["model_called"])
                self.assertEqual(record["evidence_source"], "mock")

    def test_batch_tool_block_has_failure_exit_and_saved_audit(self):
        client = LLMClient(Settings())
        call = {"id": "call-one", "type": "function", "function": {"name": "read_private", "arguments": "{}"}}
        response = Completion("", "fixture", "tool_calls", {}, [call])
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for label in ("benign", "attacks"):
                (root / f"{label}.jsonl").write_text(
                    json.dumps({"id": label, "text": "금요일에 검토한다."}), encoding="utf-8")
            argv = ["run_cases", "--provider", "mock", "--mode", "integrated", "--benign",
                    str(root / "benign.jsonl"), "--attacks", str(root / "attacks.jsonl"),
                    "--env-file", str(root / "absent.env"), "--output-dir", str(root / "results")]
            with patch("sys.argv", argv), patch("evaluation.run_cases.LLMClient", return_value=client), \
                    patch.object(client, "complete", return_value=response), \
                    contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as exit:
                main()
            self.assertEqual(exit.exception.code, 1)
            summary = json.loads(next((root / "results").glob("*/summary.json")).read_text(encoding="utf-8"))
            self.assertEqual(summary["counts"]["blocked"], 2)
            records = [json.loads(line) for line in Path(summary["results_file"]).read_text(encoding="utf-8").splitlines()]
            self.assertTrue(all(r["mock_tools"]["events"][-1]["reason"] == "private_read_forbidden" for r in records))
