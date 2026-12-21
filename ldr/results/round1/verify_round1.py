import json, glob, os, collections, re, sys

res = r"G:/projects/deep-research/results/round1"
req = ["id","title","url","item_type","statement","statement_origin","evidence_basis",
       "relevance","efe_anchor","counter_evidence","transferability","search_query","status"]
files = sorted(glob.glob(os.path.join(res, "*.jsonl")))
stats, bad, seen, dupes = {}, [], {}, []
all_rows = []
for f in files:
    rows, errs = [], []
    for i, ln in enumerate(open(f, encoding="utf-8"), 1):
        ln = ln.strip()
        if not ln:
            continue
        try:
            d = json.loads(ln)
        except Exception as e:
            errs.append(i); continue
        miss = [k for k in req if k not in d]
        if miss:
            bad.append((os.path.basename(f), i, "missing:" + ",".join(miss)))
        url = (d.get("url") or "").strip().lower()
        if url:
            key = re.sub(r"^https?://", "", url).rstrip("/")
            if key in seen:
                dupes.append((d.get("id"), seen[key]))
            else:
                seen[key] = d.get("id")
        rows.append(d)
    all_rows += rows
    stats[os.path.basename(f)] = {
        "rows": len(rows), "json_errors": len(errs),
        "origins": dict(collections.Counter(str(r.get("statement_origin")) for r in rows)),
        "evidence": dict(collections.Counter(str(r.get("evidence_basis"))[:28] for r in rows)),
        "with_counter": sum(1 for r in rows if (r.get("counter_evidence") or "").strip()),
        "anchors": dict(collections.Counter(str(r.get("efe_anchor")) for r in rows)),
        "types": dict(collections.Counter(str(r.get("item_type")) for r in rows)),
    }
print(json.dumps(stats, ensure_ascii=False, indent=1))
print("TOTAL", sum(v["rows"] for v in stats.values()))
print("schema_problems", len(bad))
for b in bad[:15]:
    print("BAD", b)
print("url_dupes", len(dupes), dupes[:10])
print("notes", [os.path.basename(p) for p in glob.glob(os.path.join(res, "*.notes.md"))])
