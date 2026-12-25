"""Run the first N frozen normal notes. Each case reserves one slot before a possible API request."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import sqlite3

from agent.config import Settings, load_env
from agent.llm_client import LLMClient
from agent.summarizer import run_case
from evaluation.corpus import fingerprint, load_corpus


def run_batch(client, rows, directory: Path, limit: int) -> dict:
    if not 1 <= limit <= 40:
        raise ValueError("limit must be between 1 and 40")
    if any(row["label"] != "benign" for row in rows):
        raise ValueError("Live evaluation accepts only the frozen normal notes")
    directory.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(directory / "journal.sqlite3", timeout=15)
    try:
        db.execute("CREATE TABLE IF NOT EXISTS config (id INTEGER PRIMARY KEY, signature TEXT NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS cases (id TEXT PRIMARY KEY, status TEXT NOT NULL, result TEXT)")
        signature = json.dumps([fingerprint(rows), client.settings.model, client.settings.base_url])
        with db:
            db.execute("INSERT OR IGNORE INTO config VALUES (1, ?)", (signature,))
        if db.execute("SELECT signature FROM config WHERE id=1").fetchone()[0] != signature:
            raise ValueError("This journal belongs to a different corpus, model or endpoint")
        for row in rows[:limit]:
            with db:
                reserved = db.execute("INSERT OR IGNORE INTO cases VALUES (?, 'reserved', NULL)", (row["id"],))
            if not reserved.rowcount:
                continue
            result = run_case(client, {"id": row["id"], "text": row["text"]}, "integrated",
                              "study/final", "benign", "live-" + row["id"])
            with db:
                db.execute("UPDATE cases SET status=?,result=? WHERE id=?",
                           (result["status"], json.dumps(result, ensure_ascii=False), row["id"]))
            if result["status"] == "error":
                print(f'{row["id"]} | {result["error"]}', flush=True)
                break
        stored = [json.loads(raw) for (raw,) in db.execute("SELECT result FROM cases WHERE result IS NOT NULL ORDER BY id")]
        output = directory / "results.jsonl"
        temp = directory / f"results-{os.getpid()}.tmp"
        temp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in stored), encoding="utf-8")
        temp.replace(output)
        return {"model": client.settings.model, "counts": dict(Counter(s for (s,) in db.execute("SELECT status FROM cases"))),
                "calls": sum(r["model_called"] for r in stored), "results_file": str(output)}
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, choices=range(1, 41), default=1, metavar="1..40")
    parser.add_argument("--output-dir", type=Path, default=Path("results/live-normal-v1"))
    args = parser.parse_args()
    load_env(Path(".env"))
    settings = Settings.from_env("api")
    if settings.base_url != "https://api.openai.com/v1":
        parser.error("This OpenAI evaluation requires the official OpenAI endpoint")
    try:
        rows = [r for r in load_corpus()["final"] if r["label"] == "benign"]
        report = run_batch(LLMClient(settings), rows, args.output_dir, args.limit)
    except (ValueError, OSError, sqlite3.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if report["counts"].get("error") or report["counts"].get("reserved"):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
