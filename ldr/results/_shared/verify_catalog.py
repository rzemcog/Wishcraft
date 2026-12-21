#!/usr/bin/env python3
"""Acceptance check for a research-campaign round directory.

Usage: python verify_catalog.py <round_dir> [required_key ...]

Reads every *.jsonl in the directory, parses each line, reports per-file row
counts and JSON errors, missing required keys, how many rows carry
counter-evidence, distributions of statement_origin and evidence_basis, and
duplicate source addresses across all files.

A worker's reported record count is accepted only when this script agrees.
"""
import collections
import glob
import json
import os
import re
import sys

DEFAULT_KEYS = [
    "id", "title", "url", "item_type", "statement", "statement_origin",
    "evidence_basis", "relevance", "efe_anchor", "counter_evidence",
    "transferability", "search_query", "status",
]


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    directory = sys.argv[1]
    required = sys.argv[2:] or DEFAULT_KEYS
    files = sorted(glob.glob(os.path.join(directory, "*.jsonl")))
    if not files:
        print("no .jsonl files under", directory)
        return 1
    problems, seen, dupes, rows_all = [], {}, [], []
    for path in files:
        name, rows, errors = os.path.basename(path), [], 0
        for number, line in enumerate(open(path, encoding="utf-8"), 1):
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except Exception:
                errors += 1
                continue
            missing = [key for key in required if key not in record]
            if missing:
                problems.append((name, number, "missing:" + ",".join(missing)))
            url = (record.get("url") or "").strip().lower()
            if url:
                key = re.sub(r"^https?://", "", url).rstrip("/")
                if key in seen:
                    dupes.append((record.get("id"), seen[key]))
                else:
                    seen[key] = record.get("id")
            rows.append(record)
        rows_all += rows
        print(json.dumps({
            "file": name,
            "rows": len(rows),
            "json_errors": errors,
            "with_counter_evidence": sum(
                1 for r in rows if (r.get("counter_evidence") or "").strip()),
            "statement_origin": dict(collections.Counter(
                str(r.get("statement_origin")) for r in rows)),
            "evidence_basis": dict(collections.Counter(
                str(r.get("evidence_basis"))[:28] for r in rows)),
        }, ensure_ascii=False))
    print("TOTAL_ROWS", len(rows_all))
    print("MISSING_KEYS", len(problems))
    for problem in problems[:20]:
        print("BAD", problem)
    print("DUPLICATE_URLS", len(dupes), dupes[:10])
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
