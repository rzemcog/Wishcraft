import json, re, glob, os

REQ = ["id","title","url","item_type","statement","statement_origin","evidence_basis",
       "relevance","efe_anchor","counter_evidence","transferability","search_query","status"]
base = r"G:/projects/deep-research/results"
ANCHOR_RE = re.compile(r"(?<![A-Za-z0-9-])((?:C-\d{2}|Q-\d{2}|D-0\d{2}|T-[A-Z]{2,6}))")
filled = []
needs = []
for f in sorted(glob.glob(os.path.join(base, "round*", "*.jsonl"))):
    rows = [json.loads(l) for l in open(f, encoding="utf-8") if l.strip()]
    changed = False
    for d in rows:
        if "efe_anchor" not in d:
            found = ANCHOR_RE.findall((d.get("relevance") or "") + " " + (d.get("statement") or ""))
            seen, uniq = set(), []
            for a in found:
                if a not in seen:
                    seen.add(a); uniq.append(a)
            if uniq:
                d["efe_anchor"] = ", ".join(uniq); filled.append(d["id"])
            else:
                d["efe_anchor"] = "needs_parent_review"; needs.append(d["id"])
            changed = True
    if changed:
        open(f, "w", encoding="utf-8").write("\n".join(json.dumps(d, ensure_ascii=False) for d in rows) + "\n")

# Индекс дедупликации по всем раундам
lines = ["Индекс всех записей кампании. Формат строки: идентификатор | название | адрес.",
         "Обновляется скриптом _shared/gen_dedupe_index.py; используется подисследователями для дедупликации.", ""]
n = 0
for f in sorted(glob.glob(os.path.join(base, "round*", "*.jsonl"))):
    for d in [json.loads(l) for l in open(f, encoding="utf-8") if l.strip()]:
        lines.append(" | ".join([str(d.get("id")), (d.get("title") or "")[:140], (d.get("url") or "")[:120]]))
        n += 1
out = os.path.join(base, "_shared", "dedupe-index.txt")
open(out, "w", encoding="utf-8").write("\n".join(lines))
print("anchors filled from text:", len(filled))
print("needs_parent_review:", len(needs), needs[:20])
print("dedupe index rows:", n)

# Повторная проверка обязательных полей
miss = 0
for f in sorted(glob.glob(os.path.join(base, "round*", "*.jsonl"))):
    for d in [json.loads(l) for l in open(f, encoding="utf-8") if l.strip()]:
        miss += sum(1 for k in REQ if k not in d)
print("missing required keys now:", miss)
