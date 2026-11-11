# scripts/27_mask_pii.py  (DRY-RUN varsayılan; --apply ile uygular)
import json, shutil, sys
from pathlib import Path
ap = "--apply" in sys.argv
final = Path("data/final")
DEGISIM = {"532 680 91 08": "[TELEFON]", "580-9099821": "[HESAP_NO]"}
yedek = final / "_backup_before_pii"
for s in ("train", "validation", "test"):
    f = final / f"{s}.jsonl"
    out, n = [], 0
    for l in open(f, encoding="utf-8"):
        if not l.strip(): continue
        r = json.loads(l)
        for k, v in DEGISIM.items():
            if k in r["text"]:
                r["text"] = r["text"].replace(k, v); n += 1
        out.append(json.dumps(r, ensure_ascii=False) + "\n")
    print(s, "değişen:", n)
    if ap:
        yedek.mkdir(exist_ok=True)
        if not (yedek / f.name).exists(): shutil.copy2(f, yedek / f.name)
        open(f, "w", encoding="utf-8", newline="").writelines(out)