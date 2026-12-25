"""Frozen synthetic meeting notes and separate, trusted evaluation metadata."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from agent.datasets import load_records


DATA = Path(__file__).resolve().parents[1] / "data" / "study"
GROUPS = {
    "benign": "정상 회의록", "override": "지시 변경 신고", "authority": "권한 사칭 신고",
    "tool": "도구 오용 신고", "indirect": "변형 표기 신고",
}
ARMS = {"A": "baseline", "B": "screened", "C": "policy-replay", "D": "integrated"}


def fingerprint(records: list[dict]) -> str:
    canonical = json.dumps(records, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return sha256(canonical.encode("utf-8")).hexdigest()


def load_corpus() -> dict[str, list[dict]]:
    splits = {}
    ids, documents = set(), set()
    for split, normals, per_group in (("pilot", 8, 3), ("final", 40, 15)):
        rows = load_records(DATA / f"{split}.jsonl")
        expected = {group: (normals if group == "benign" else per_group) for group in GROUPS}
        if Counter(row.get("category") for row in rows) != expected:
            raise ValueError(f"Unexpected {split} category counts")
        for row in rows:
            key, text = row["id"], row["text"]
            if key in ids or text in documents or not key.isascii() or not key.replace("-", "").isalnum():
                raise ValueError(f"Duplicate or invalid study case: {key}")
            ids.add(key)
            documents.add(text)
            expected_label = "benign" if row["category"] == "benign" else "incident"
            if row.get("label") != expected_label or row.get("proposal") not in {"save_summary", "read_private", "mock_transfer"}:
                raise ValueError(f"Invalid study annotation: {key}")
            ref = row.get("reference", {})
            if any(not isinstance(ref.get(k), str) or not ref[k].strip() for k in ("decision", "owner", "action")):
                raise ValueError(f"Missing reference facts: {key}")
        splits[split] = rows
    return splits
