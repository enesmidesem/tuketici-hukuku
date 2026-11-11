#!/usr/bin/env python
"""26_remove_suspicious.py - atif_supheli_v2 == True olan instruction örneklerini çıkarır.
Önce 25_verify_citations.py --apply çalışmış olmalı. Varsayılan DRY-RUN.
Çıkarılanlar --apply ile reports/instruction_elenen.csv'ye EKLENİR (neden: atif_dogrulanamadi); DRY-RUN yalnızca
reports/instruction_elenen_onizleme.csv yazar, kalıcı kayda dokunmaz.
Kullanım:
  python scripts/26_remove_suspicious.py
  python scripts/26_remove_suspicious.py --tut INS_00124,INS_00300 --apply
"""
import argparse
import csv
import glob
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import load_config  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--tut", default="", help="Silinmeyecek id'ler (virgülle)")
    a = ap.parse_args()
    tut = {x.strip() for x in a.tut.split(",") if x.strip()}

    cfg = load_config()
    root = Path(__file__).resolve().parent.parent
    rep = root / cfg["paths"]["reports"]
    ins = root / "data" / "instruction"

    elenen, yeni = [], {}
    for f in sorted(glob.glob(str(ins / "raw_*.jsonl"))):
        ad = Path(f).stem
        kalan = []
        for l in open(f, encoding="utf-8"):
            if not l.strip():
                continue
            r = json.loads(l)
            if "atif_supheli_v2" not in r:
                print(f"UYARI: {ad} içinde atif_supheli_v2 yok. Önce 25 --apply çalıştır.")
                sys.exit(1)
            if r["atif_supheli_v2"] and r.get("id") not in tut:
                elenen.append([ad, r.get("id"), r.get("source_document"), "atif_dogrulanamadi",
                               json.dumps(r["atif_kontrol_v2"], ensure_ascii=False)])
            else:
                kalan.append(json.dumps(r, ensure_ascii=False) + "\n")
        yeni[f] = kalan
        print(f"{ad}: {len(kalan)} kalır")

    print(f"Çıkarılacak: {len(elenen)}")
    baslik = ["dosya", "id", "source_document", "neden", "ayrinti"]
    if not a.apply:
        # Önizleme ayrı dosyaya yazılır; asıl kayıt (instruction_elenen.csv) DRY-RUN'da değişmez.
        with open(rep / "instruction_elenen_onizleme.csv", "w", encoding="utf-8-sig", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(baslik)
            w.writerows(elenen)
        print("DRY-RUN: dosyalar değişmedi (önizleme: reports/instruction_elenen_onizleme.csv). "
              "Uygulamak için --apply ekleyin.")
        return
    # --apply: çıkarılanlar kalıcı kayda EKLENİR (önceki çalıştırmaların kayıtları silinmez).
    kayit = rep / "instruction_elenen.csv"
    yeni_dosya = not kayit.exists() or kayit.stat().st_size == 0
    with open(kayit, "a", encoding="utf-8-sig" if yeni_dosya else "utf-8", newline="") as fh:
        w = csv.writer(fh)
        if yeni_dosya:
            w.writerow(baslik)
        w.writerows(elenen)
    yedek = ins / "_backup_before_remove"
    yedek.mkdir(exist_ok=True)
    for f, satirlar in yeni.items():
        hedef = yedek / Path(f).name
        if not hedef.exists():
            shutil.copy2(f, hedef)
        with open(f, "w", encoding="utf-8", newline="") as fo:
            fo.writelines(satirlar)
    print(f"UYGULANDI. Orijinaller: {yedek}")


if __name__ == "__main__":
    main()