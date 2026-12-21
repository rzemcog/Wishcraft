import json, glob, os

src = r"G:/projects/deep-research/results/round1"
out_path = r"G:/projects/deep-research/results/_shared/dedupe-index.txt"
os.makedirs(os.path.dirname(out_path), exist_ok=True)
lines = ["Каталог записей раунда 1. Строка: идентификатор | название | адрес. Нужно для дедупликации.", ""]
rows = []
for f in sorted(glob.glob(os.path.join(src, "*.jsonl"))):
    for ln in open(f, encoding="utf-8"):
        ln = ln.strip()
        if not ln:
            continue
        try:
            d = json.loads(ln)
        except Exception:
            continue
        rows.append((d.get("id"), (d.get("title") or "")[:140], (d.get("url") or "")[:120]))
for r in rows:
    lines.append(" | ".join(str(x) for x in r))
open(out_path, "w", encoding="utf-8").write("\n".join(lines))
print("rows", len(rows), "->", out_path)
