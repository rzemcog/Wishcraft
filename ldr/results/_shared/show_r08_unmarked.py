import json

path = r"G:/projects/deep-research/results/round2/R08.jsonl"
for ln in open(path, encoding="utf-8"):
    d = json.loads(ln)
    if d.get("efe_anchor") == "needs_parent_review":
        print("---", d.get("id"), "|", (d.get("title") or "")[:90])
        print("   ST:", (d.get("statement") or "")[:200])
        print("   RL:", (d.get("relevance") or "")[:260])
