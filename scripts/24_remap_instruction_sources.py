#!/usr/bin/env python
"""24_remap_instruction_sources.py - dedup'ta kopya olarak elenen kaynak dokümanları temsilci karara eşler.

Neden: Bir instruction örneği, sonradan corpus'tan elenmiş (başka bir kararın yakın/tam kopyası
bulunmuş) bir karardan üretilmişse, o örnek corpus'taki temsilci karardan ayrı bir "kaynak" gibi
görünür. Instruction setini source_document'a göre train/val/test'e bölerken kopya karar çiftleri
farklı kümelere düşerse sızıntı (leakage) olur. Eşleme, kopya çifti aynı kaynağa bağlar.

Ne yapar (yalnızca source_document'ı corpus'ta OLMAYAN ve dedup log'unda bulunan örneklere):
  source_document_orijinal  <- eski değer (zaten varsa dokunulmaz)
  source_document           <- temsilci karar
  source_remap_jaccard      <- kopya çiftinin Jaccard değeri (tam kopya için 1.0)
Alıntıların temsilci metinde de geçtiğini DOĞRULAMAZ: eşlemeden sonra 12_verify_citations.py
çalıştırılmalı (yakın kopya metinleri %100 aynı değildir).

Varsayılan DRY-RUN: dosyaları değiştirmez. --apply: önce data/instruction/_backup_before_remap/
altına yedek alır (yedek varsa üzerine yazmaz), sonra raw_*.jsonl dosyalarını günceller.

Kullanım:
  python scripts/24_remap_instruction_sources.py            # sadece rapor
  python scripts/24_remap_instruction_sources.py --apply
"""
import argparse
import csv
import glob
import json
import shutil
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import load_config  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()

    cfg = load_config()
    root = Path(__file__).resolve().parent.parent
    final, rep = root / cfg["paths"]["final"], root / cfg["paths"]["reports"]
    ins = root / "data" / "instruction"

    S = set()
    for split in ("train", "validation", "test"):
        f = final / f"{split}.jsonl"
        if f.exists():
            for l in open(f, encoding="utf-8"):
                if l.strip():
                    S.add(json.loads(l)["document_id"].split("_chunk")[0])

    esle = {}
    with open(rep / "yargitay_dedup_log.csv", encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            esle[r["document_id"]] = (r["eslesen"], r.get("jaccard", ""), r["tur"])

    degisen, dosya_say, atlanan = Counter(), Counter(), Counter()
    yeni_icerik = {}
    for f in sorted(glob.glob(str(ins / "raw_*.jsonl"))):
        satirlar = []
        for l in open(f, encoding="utf-8"):
            if not l.strip():
                satirlar.append(l)
                continue
            r = json.loads(l)
            d = r.get("source_document")
            if d not in S and d in esle:
                tem, j, tur = esle[d]
                if tem not in S:
                    atlanan[d] += 1  # temsilci de corpus'ta değil: dokunma
                else:
                    r.setdefault("source_document_orijinal", d)
                    r["source_document"] = tem
                    r["source_remap_jaccard"] = float(j) if j not in ("", None) else None
                    degisen[(d, tem)] += 1
                    dosya_say[Path(f).name] += 1
                l = json.dumps(r, ensure_ascii=False) + "\n"
            elif d not in S:
                atlanan[d] += 1
            satirlar.append(l if l.endswith("\n") else l + "\n")
        yeni_icerik[f] = satirlar

    print(f"Eşlenecek örnek: {sum(degisen.values())} ({len(degisen)} kaynak doküman)")
    for (d, tem), n in sorted(degisen.items(), key=lambda kv: -kv[1]):
        print(f"  {d} -> {tem}: {n} örnek")
    for dn, n in sorted(dosya_say.items()):
        print(f"  dosya {dn}: {n} örnek değişecek")
    if atlanan:
        print(f"Eşlenemeyen (corpus'ta yok ve dedup log'unda yok): {sum(atlanan.values())} örnek, "
              f"{len(atlanan)} doküman: {sorted(atlanan)[:5]}")

    if not a.apply:
        print("\nDRY-RUN: dosyalar değişmedi. Uygulamak için --apply ekleyin.")
        return
    yedek = ins / "_backup_before_remap"
    yedek.mkdir(exist_ok=True)
    for f, satirlar in yeni_icerik.items():
        hedef = yedek / Path(f).name
        if not hedef.exists():
            shutil.copy2(f, hedef)
        with open(f, "w", encoding="utf-8", newline="") as fo:
            fo.writelines(satirlar)
    print(f"\nUYGULANDI. Orijinaller: {yedek}")
    print("Sonraki adım: python scripts/12_verify_citations.py (kendi kullandığın argümanlarla)")


if __name__ == "__main__":
    main()