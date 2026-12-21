import json

src = r"G:/projects/deep-research/results/round2"
need = {"R06.jsonl": "transferability", "R08.jsonl": "efe_anchor"}
for fname, field in need.items():
    print("=====", fname, "missing:", field)
    for i, ln in enumerate(open(src + "/" + fname, encoding="utf-8"), 1):
        ln = ln.strip()
        if not ln:
            continue
        d = json.loads(ln)
        if field not in d:
            print("---", d.get("id"), "|", (d.get("title") or "")[:90])
            print("    statement:", (d.get("statement") or "")[:220])
            print("    relevance:", (d.get("relevance") or "")[:220])
