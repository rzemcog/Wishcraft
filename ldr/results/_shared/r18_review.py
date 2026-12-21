import json, re

path = r"G:/projects/deep-research/results/round3/R18.jsonl"
rows = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
print("rows:", len(rows))
for d in rows:
    rel = d.get("relevance") or ""
    m = re.search(r"(R\d{2}-\d{3})", rel)
    tr = (d.get("transferability") or "")[:70].replace("\n", " ")
    print(f"{d['id']} -> {m.group(1) if m else '?'} | {tr}")
