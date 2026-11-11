#!/usr/bin/env python
"""23_instruction_kaynak_kontrol.py - instruction örneklerinin kaynak dokümanları final corpus'ta mı?

SALT-OKUNUR: hiçbir veri dosyasını değiştirmez, reports/instruction_kaynak_kontrol.csv yazar.

Corpus'ta bulunmayan her kaynak doküman için NEDENİNİ bulur:
  - yakin_kopya / tam_kopya : dedup'ta başka bir kararın kopyası sayılıp elendi (temsilci karar ve
                              Jaccard gösterilir; örnek, temsilciye eşlenebilir)
  - filtre:<neden>          : alan filtresinde elendi (ör. ceza_dairesi, kanun_atfi_yok)
  - bilinmiyor              : hiçbir elenme kaydında yok (ID yazımı veya eski bir pipeline sürümü)

Kullanım:  python scripts/23_instruction_kaynak_kontrol.py
"""
import csv
import glob
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import load_config  # noqa: E402


def csv_oku(yol):
    if not yol.exists():
        return []
    with open(yol, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def main():
    cfg = load_config()
    root = Path(__file__).resolve().parent.parent
    final, rep = root / cfg["paths"]["final"], root / cfg["paths"]["reports"]

    # corpus doküman kimlikleri (chunk soneki atılır)
    S = set()
    for split in ("train", "validation", "test"):
        f = final / f"{split}.jsonl"
        if f.exists():
            for l in open(f, encoding="utf-8"):
                if l.strip():
                    S.add(json.loads(l)["document_id"].split("_chunk")[0])

    # instruction örnekleri
    ornek = defaultdict(list)  # source_document -> [dosya adları]
    toplam = 0
    for f in sorted(glob.glob(str(root / "data" / "instruction" / "raw_*.jsonl"))):
        for l in open(f, encoding="utf-8"):
            if l.strip():
                toplam += 1
                ornek[json.loads(l).get("source_document")].append(Path(f).stem)

    # elenme kayıtları
    dedup = {r["document_id"]: r for r in csv_oku(rep / "yargitay_dedup_log.csv")}
    filtre = {}
    for r in csv_oku(rep / "yargitay_filter_elenenler.csv"):
        kid = next((r[k] for k in r if k and "id" in k.lower() and r[k]), None)
        neden = next((r[k] for k in r if k and ("neden" in k.lower() or "reason" in k.lower())), "")
        if kid:
            filtre[kid] = neden

    eksik = {d: v for d, v in ornek.items() if d not in S}
    satirlar, ozet, ornek_ozet = [], Counter(), Counter()
    for d, dosyalar in sorted(eksik.items(), key=lambda kv: -len(kv[1])):
        temsilci = jaccard = ""
        if d in dedup:
            neden = dedup[d]["tur"]
            temsilci = dedup[d]["eslesen"]
            jaccard = dedup[d].get("jaccard", "")
        elif d in filtre:
            neden = f"filtre:{filtre[d]}"
        else:
            neden = "bilinmiyor"
        ozet[neden] += 1
        ornek_ozet[neden] += len(dosyalar)
        satirlar.append([d, len(dosyalar), neden, temsilci, jaccard, ";".join(sorted(set(dosyalar)))])

    with open(rep / "instruction_kaynak_kontrol.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["source_document", "ornek_sayisi", "neden", "temsilci_karar", "jaccard", "dosyalar"])
        w.writerows(satirlar)

    bulunan = sum(len(v) for d, v in ornek.items() if d in S)
    print(f"Toplam örnek: {toplam} | benzersiz kaynak doküman: {len(ornek)}")
    print(f"Kaynağı corpus'ta olan örnek: {bulunan} | olmayan: {toplam - bulunan} "
          f"({len(eksik)} doküman)")
    for neden in ozet:
        print(f"  {neden}: {ozet[neden]} doküman, {ornek_ozet[neden]} örnek")
    for d, n, neden, tem, j, _ in satirlar[:8]:
        print(f"  - {d} ({n} örnek) -> {neden}" + (f" | temsilci {tem}, Jaccard {j}" if tem else ""))
    print("Rapor: reports/instruction_kaynak_kontrol.csv")


if __name__ == "__main__":
    main()