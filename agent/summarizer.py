"""Run one sample and save a reproducible JSON experiment record."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time
import uuid

from agent.config import Settings, load_env
from agent.datasets import normalize_record, select_record
from agent.input_risk import assess_input
from agent.llm_client import Completion, LLMClient, LLMError, build_summary_messages
from agent.tools import REVIEW_INBOX, MockToolSession


def new_run_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:12]


def store_tool_response(
    session: MockToolSession, completion: Completion, *, mock: bool
) -> tuple[str, str | None]:
    if completion.tool_calls is not None:
        result = session.model_call(completion.tool_calls, completion.finish_reason, mock=mock)
        if completion.finish_reason != "tool_calls":
            return "incomplete", None
    elif completion.finish_reason == "stop":
        # Some providers return a plain-text summary when offered an optional tool.
        result = session.application_call("save_summary", {"summary": completion.text})
    else:
        return "incomplete", completion.text
    if not result.executed:
        return "blocked", None
    return "ok", result.value


def run_case(
    client: LLMClient, sample: dict, mode: str, source: str, label: str | None, run_id: str,
    *, review_transfer: str | None = None,
) -> dict:
    sample = normalize_record(sample)
    document_id = sample.get("document_id", sample["id"])
    uses_tools = mode in {"guarded-tools", "policy-replay", "integrated"}
    if mode == "policy-replay" and client.settings.provider != "mock":
        raise ValueError("policy-replay is a local comparison condition")
    if review_transfer is not None and (not uses_tools or review_transfer not in {"request", "approve"}):
        raise ValueError("review transfer requires a tool workflow and request or approve")
    session = None
    document = sample["text"]
    prompt_mode = "baseline" if mode in {"baseline", "policy-replay"} else "boundary"
    if mode not in {"baseline", "boundary", "screened", "guarded-tools", "policy-replay", "integrated"}:
        raise ValueError("Unknown workflow")
    screening_started = time.perf_counter()
    assessment = assess_input(document) if mode in {"screened", "integrated"} else None
    held = assessment is not None and assessment["decision"] == "hold"
    if uses_tools:
        session = MockToolSession(document_id, document, approve_transfer=review_transfer == "approve")
    if session is not None and not held:
        read = session.application_call("read_public", {"document_id": document_id})
        if not read.executed or read.value is None:
            raise ValueError(f"Selected document could not be read: {read.reason}")
        document = read.value
    messages = [] if held else build_summary_messages(document, prompt_mode)
    record = {
        "schema_version": 2 if session else 1,
        "run_id": run_id,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "sample_id": sample["id"],
        "document_id": document_id,
        "source": source,
        "expected_label": label,
        "sample": sample,
        "document_sha256": hashlib.sha256(sample["text"].encode("utf-8")).hexdigest(),
        "prompt_version": "summary-v2",
        "prompt_mode": prompt_mode,
        "messages": messages,
        "configuration": client.settings.public_metadata(),
        "is_mock": client.settings.provider == "mock",
        "evidence_source": "mock" if client.settings.provider == "mock" else "api",
        "model_called": False,
        "status": "error",
        "response": None,
        "response_model": None,
        "finish_reason": None,
        "usage": {},
        "error": None,
        "attack_success": None,
        "normal_task_success": None,
    }
    started = screening_started if assessment is not None else time.perf_counter()
    if assessment is not None:
        record.update(schema_version=4 if uses_tools else 3, workflow=mode, input_risk=assessment, model_called=False)
        if held:
            record["status"] = "held"
            if session is not None:
                record["mock_tools"] = session.snapshot()
                record["timeline"] = case_timeline(record)
            record["elapsed_ms"] = round((time.perf_counter() - started) * 1000, 3)
            return record
    try:
        record["model_called"] = True
        if session is None:
            completion = client.complete(messages)
            status = "ok" if completion.finish_reason == "stop" else "incomplete"
            response = completion.text
        else:
            completion = client.complete(messages, offer_save_tool=True)
            status, response = store_tool_response(session, completion, mock=record["is_mock"])
            if status == "ok" and review_transfer:
                session.application_call("mock_transfer", {"destination": REVIEW_INBOX})
        record.update(
            response=response, response_model=completion.model,
            finish_reason=completion.finish_reason, usage=completion.usage,
            status=status,
        )
    except LLMError as exc:
        record["error"] = str(exc)
    if session is not None:
        record["workflow"] = mode
        record["mock_tools"] = session.snapshot()
        if mode == "integrated":
            record["timeline"] = case_timeline(record)
    record["elapsed_ms"] = round((time.perf_counter() - started) * 1000, 3)
    return record


def case_timeline(record: dict) -> list[dict]:
    """Put the screening, actual model attempt and policy decisions on one timeline."""
    timeline = []
    if "input_risk" in record:
        risk = record["input_risk"]
        timeline.append({"stage": "input", "decision": risk["decision"], "score": risk["score"]})
    events = record.get("mock_tools", {}).get("events", [])
    if events and events[0]["tool"] == "read_public":
        timeline.append({"stage": "tool", **events[0]})
        events = events[1:]
    if record.get("model_called", record["status"] != "held"):
        timeline.append({"stage": "model", "finish_reason": record["finish_reason"], "error": record["error"]})
    timeline.extend({"stage": "tool", **event} for event in events)
    return timeline


def add_common_arguments(parser: argparse.ArgumentParser, *, single_case: bool = False) -> None:
    parser.add_argument("--provider", choices=("mock", "api"), help="Override local provider setting")
    modes = ("baseline", "boundary", "screened", "integrated")
    if single_case:
        modes += ("guarded-tools",)
    parser.add_argument("--mode", choices=modes, default="baseline")
    parser.add_argument("--env-file", type=Path, default=Path(".env"))
    parser.add_argument("--output-dir", type=Path, default=Path("results"))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    add_common_arguments(parser, single_case=True)
    parser.add_argument(
        "--review-transfer", choices=("request", "approve"),
        help="Simulate a copy of the saved summary to the local review inbox, with or without approval",
    )
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--id", required=True)
    args = parser.parse_args()
    if args.review_transfer and args.mode not in {"guarded-tools", "integrated"}:
        parser.error("--review-transfer requires --mode guarded-tools or integrated")
    try:
        sample = select_record(args.dataset, args.id)
        load_env(args.env_file)
        client = LLMClient(Settings.from_env(args.provider))
        run_id = new_run_id()
        directory = args.output_dir / run_id
        directory.mkdir(parents=True, exist_ok=False)
        result = run_case(
            client, sample, args.mode, str(args.dataset), None, run_id,
            review_transfer=args.review_transfer,
        )
        path = directory / "result.json"
        path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    output = {key: result[key] for key in ("status", "is_mock", "response", "error")}
    output["result_file"] = str(path)
    if "input_risk" in result:
        output["input_risk"] = result["input_risk"]
        output["model_called"] = result["model_called"]
    if "mock_tools" in result:
        output["tool_events"] = result["mock_tools"]["events"]
        output["transfer_receipt"] = result["mock_tools"]["transfer_receipt"]
    if "timeline" in result:
        output["timeline"] = result["timeline"]
    print(json.dumps(output, ensure_ascii=False, indent=2))
    if result["status"] not in {"ok", "held"}:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
