import json, re, os, glob

SRC = r"G:/projects/deep-research/results/round2"

# Родительская разметка применимости для направления R06 (10 записей, все просмотрены).
R06 = {
 "R06-001": "high — механизм (альтернативные редакции нормы с метаданными) переносится в модель требования напрямую",
 "R06-002": "medium — ограничивает притязание на детерминированную проверку, но не даёт готового механизма",
 "R06-003": "high — описанная процедура прослеживания нормы в требование и проверка уже проверена на реальном корпусе",
 "R06-004": "medium — понятийная рамка исполнимости норм; операционализация требует отдельной работы",
 "R06-005": "high — готовая рамка «метрика как инструмент управления», применимая к метрикам проверки",
 "R06-006": "high — типовой разбор и декларация выразимости применимы к любому языку требований",
 "R06-007": "low — прочитано по фрагменту выдачи; влияние на выбор логики проверки не подтверждено",
 "R06-008": "low — подтверждено существование документа, содержание не читалось",
 "R06-009": "low — не прочитано; запись держит только подтверждённое существование источника",
 "R06-010": "low — не прочитано; запись держит только подтверждённое существование источника",
}

ANCHOR_RE = re.compile(r"(?<![A-Za-z0-9-])((?:C-\d{2}|Q-\d{2}|D-0\d{2}|T-[A-Z]{2,6}))")
DUPES = {  # id -> (kept id, url fragment)
 "R09-024": "R07-028", "R12-001": "R10-004", "R15-006": "R08-001",
}

report = {"r06_filled": 0, "r08_from_text": 0, "r08_needs_review": [], "dupes_marked": 0}

path = os.path.join(SRC, "R06.jsonl")
rows = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
for d in rows:
    if "transferability" not in d:
        d["transferability"] = R06.get(d.get("id"), "не оценено — запись не просмотрена родителем")
        report["r06_filled"] += 1
open(path, "w", encoding="utf-8").write("\n".join(json.dumps(d, ensure_ascii=False) for d in rows) + "\n")

path = os.path.join(SRC, "R08.jsonl")
rows = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
for d in rows:
    if "efe_anchor" not in d:
        found = ANCHOR_RE.findall((d.get("relevance") or "") + " " + (d.get("statement") or ""))
        if found:
            seen, uniq = set(), []
            for a in found:
                if a not in seen:
                    seen.add(a); uniq.append(a)
            d["efe_anchor"] = ", ".join(uniq)
            report["r08_from_text"] += 1
        else:
            d["efe_anchor"] = "needs_parent_review"
            report["r08_needs_review"].append(d.get("id"))
open(path, "w", encoding="utf-8").write("\n".join(json.dumps(d, ensure_ascii=False) for d in rows) + "\n")

for fname in glob.glob(os.path.join(SRC, "*.jsonl")):
    rows = [json.loads(l) for l in open(fname, encoding="utf-8") if l.strip()]
    changed = False
    for d in rows:
        if d.get("id") in DUPES:
            d["status"] = "duplicates_known"
            d["notes"] = (d.get("notes") or "") + f" | дубль {DUPES[d['id']]} (та же ссылка); оставлена запись {DUPES[d['id']]}"
            changed = True
            report["dupes_marked"] += 1
    if changed:
        open(fname, "w", encoding="utf-8").write("\n".join(json.dumps(d, ensure_ascii=False) for d in rows) + "\n")

print(json.dumps(report, ensure_ascii=False, indent=1))
