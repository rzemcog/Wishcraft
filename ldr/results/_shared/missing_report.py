import json, glob, os, collections

REQ = ["id","title","url","item_type","statement","statement_origin","evidence_basis",
       "relevance","efe_anchor","counter_evidence","transferability","search_query","status"]
base = r"G:/projects/deep-research/results"
counts = collections.Counter(); rows_by_file = {}
for f in sorted(glob.glob(os.path.join(base, "round*", "*.jsonl"))):
    rd = os.path.basename(os.path.dirname(f)); name = os.path.basename(f)
    n = 0
    for ln in open(f, encoding="utf-8"):
        ln = ln.strip()
        if not ln:
            continue
        d = json.loads(ln); n += 1
        for k in REQ:
            if k not in d:
                counts[(rd, name, k)] += 1
    rows_by_file[f"{rd}/{name}"] = n
print("rows per file:", json.dumps(rows_by_file, ensure_ascii=False, indent=1))
print("TOTAL ROWS", sum(rows_by_file.values()))
print("MISSING (round, file, field) -> count")
for k, v in counts.most_common():
    print(" ", k, v)
