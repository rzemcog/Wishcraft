import json

# Разметка привязки к карте направлений EFE для семи записей R08, сделанная родителем
# по тексту полей statement и relevance этих же записей.
MARK = {
 "R08-012": "C-14, C-23, Q-05",
 "R08-015": "C-10, D-004, Q-05",
 "R08-019": "C-14, C-08, Q-05",
 "R08-020": "C-14, C-19, Q-05",
 "R08-021": "C-14, C-17, Q-05",
 "R08-022": "C-14, C-03, Q-05",
 "R08-025": "C-14, C-23, D-003",
}
path = r"G:/projects/deep-research/results/round2/R08.jsonl"
rows = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
done = []
for d in rows:
    if d.get("id") in MARK:
        d["efe_anchor"] = MARK[d["id"]]
        done.append(d["id"])
open(path, "w", encoding="utf-8").write("\n".join(json.dumps(d, ensure_ascii=False) for d in rows) + "\n")
print("marked:", len(done), done)

rest = [d["id"] for d in rows if d.get("efe_anchor") == "needs_parent_review"]
print("still unmarked:", rest)

# Какие направления раунда 2 не имеют протокола поиска
import glob, os
for f in sorted(glob.glob(r"G:/projects/deep-research/results/round2/R*.jsonl")):
    n = f.replace(".jsonl", ".notes.md")
    print("notes:", os.path.basename(n), "yes" if os.path.exists(n) else "MISSING")
