"""產生 SRDD 候選題清單（README_B 步驟 B1）。
篩選規則：5 條 SRDD 撰寫規則全部為 ✅；排除描述含特定關鍵字；
每個優先類別以 random.seed(42) 隨機抽 5 題。"""
import csv, random, re, sys
src, out = sys.argv[1], sys.argv[2]
EXCLUDE = ["3d", "multiplayer", "online", "camera", "video", "real-time graphics", " ar ", " vr ", "augmented reality", "virtual reality"]
PRIORITY = ["Board_Game", "Puzzle_Game", "Strategy_Game", "Tools_Utilities", "Notebook", "Schedule", "Office",
            "Budgeting", "Finance", "Data", "Science", "Language"]
rows = list(csv.DictReader(open(src, encoding="utf-8")))
rows = [{k.strip(): (v or "").strip() for k, v in r.items()} for r in rows]
# check.csv 的類別寫成 "Board Game"、"Tools&Utilities"，統一成底線格式
norm = lambda c: re.sub(r"[ &]+", "_", c)
for r in rows:
    r["SoftwareCategory"] = norm(r["SoftwareCategory"])
def ok(r):
    if not all(r[f"WhetherObeyRule{i}"] == "✅" for i in range(1, 6)):
        return False
    d = " " + r["SoftwareDescription"].lower() + " "
    return not any(k in d for k in EXCLUDE)
rng = random.Random(42)
picked = []
for cat in PRIORITY:
    pool = sorted([r for r in rows if r["SoftwareCategory"] == cat and ok(r)], key=lambda r: r["SoftwareName"])
    for r in rng.sample(pool, min(5, len(pool))):
        picked.append((cat, r["SoftwareName"], r["SoftwareDescription"]))
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["No", "Category", "Name", "Description"])
    for i, (c, n, d) in enumerate(picked, 1):
        w.writerow([i, c, n, d])
print(len(rows), "rows;", sum(ok(r) for r in rows), "pass filters;", len(picked), "candidates")
