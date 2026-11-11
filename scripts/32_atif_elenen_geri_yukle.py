#!/usr/bin/env python
"""32_atif_elenen_geri_yukle.py - 26_remove_suspicious.py ile çıkarılan örneklerin listesini yedekten yeniden kurar.

Neden: 26'nın eski sürümü reports/instruction_elenen.csv'yi her çalıştırmada (DRY-RUN'da bile) baştan
yazıyordu; --apply ile çıkarılan örneklerin listesi sonraki bir çalıştırmada silinmiş olabilir.
26 --apply ilk çalıştığında ham dosyaların orijinalini data/instruction/_backup_before_remove/ altına kopyalar.
Bu script yedekteki her örneği şimdiki raw_*.jsonl ile karşılaştırır: yedekte olup şimdi olmayan örnekler
çıkarılmış örneklerdir. Veriyi DEĞİŞTİRMEZ, yalnızca rapor yazar.

Kullanım (proje kökünden):
  python scripts/32_atif_elenen_geri_yukle.py            # ekrana özet
  python scripts/32_atif_elenen_geri_yukle.py --yaz      # reports/instruction_elenen.csv'yi yeniden kurar
"""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def oku(p):
    out = {}
    with open(p, encoding="utf-8") as fh:
        for l in fh:
            if l.strip():
                r = json.loads(l)
                out[r.get("id")] = r
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--yaz", action="store_true", help="reports/instruction_elenen.csv'yi yeniden yaz")
    a = ap.parse_args()
    ins = ROOT / "data" / "instruction"
    yedek = ins / "_backup_before_remove"
    if not yedek.exists():
        print(f"Yedek klasörü yok: {yedek}. 26 --apply hiç çalışmamış ya da yedek silinmiş.")
        return
    satirlar, ozet, toplam_yedek = [], Counter(), 0
    for yf in sorted(yedek.glob("raw_*.jsonl")):
        eski = oku(yf)
        toplam_yedek += len(eski)
        simdi = oku(ins / yf.name) if (ins / yf.name).exists() else {}
        for i, r in eski.items():
            if i in simdi:
                continue
            supheli = r.get("atif_supheli_v2")
            neden = "atif_dogrulanamadi" if supheli else "yedekte_var_simdi_yok"
            ayrinti = json.dumps(r.get("atif_kontrol_v2"), ensure_ascii=False) if r.get("atif_kontrol_v2") else ""
            satirlar.append([yf.stem, i, r.get("source_document"), neden, ayrinti])
            ozet[(yf.stem, neden)] += 1
    print(f"Yedekteki örnek: {toplam_yedek} | yedekte olup şimdi olmayan: {len(satirlar)}")
    for (d, n), c in sorted(ozet.items()):
        print(f"  {d}: {n} = {c}")
    if a.yaz:
        with open(ROOT / "reports" / "instruction_elenen.csv", "w", encoding="utf-8-sig", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["dosya", "id", "source_document", "neden", "ayrinti"])
            w.writerows(satirlar)
        print("Yazıldı: reports/instruction_elenen.csv")


if __name__ == "__main__":
    main()
