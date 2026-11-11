#!/usr/bin/env python
"""22_dedup_inceleme.py - Yargıtay tekrar ayıklama (05_deduplicate.py) sonucunu inceler ve
eşik seçimini VERİYLE gerekçelendirir. SALT-OKUNUR: veri dosyalarını değiştirmez.

Üretilenler (reports/ altına):
  dedup_inceleme.md              elle inceleme için örnek çiftler (farklı kısımlarıyla)
  dedup_inceleme.csv             aynı çiftler + "gerçekten aynı mı? (E/H)" sütunu (elle doldurulur)
  dedup_esik_duyarliligi.csv     farklı Jaccard eşiklerinde kaç doküman elenirdi

Konsola ayrıca şunlar yazılır:
  - tam kopya kümeleri (en çok tekrar eden kararlar ve ne oldukları)
  - yakın kopya çiftlerinin GERÇEK Jaccard dağılımı (LSH tahmini değil, tam hesap)
  - eşik duyarlılığı: eşik 0.75 / 0.8 / 0.83 / 0.85 / 0.9 / 0.95 olsaydı kaç doküman elenirdi

Eşik duyarlılığı simülasyonu, 05_deduplicate.py'deki yakin_kopya_ele() fonksiyonunu farklı
eşiklerle çağırır (yeni, doğrulamalı sürüm gerekir). Log'daki eşiğin satırı gerçek sayıyla
karşılaştırılır.

Kullanım:  python scripts/22_dedup_inceleme.py [--n 30] [--seed 42]
"""
import argparse
import csv
import difflib
import importlib.util
import json
import random
import statistics
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from common import load_config  # noqa: E402
from datasketch import MinHashLSH  # noqa: E402

spec = importlib.util.spec_from_file_location("dedup05", HERE / "05_deduplicate.py")
dd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dd)


def kisa(t, n=250):
    return " ".join(t.split())[:n]


def jaccard(a, b):
    return len(a & b) / max(len(a | b), 1)


def farklar(a, b, maks=3, baglam=6):
    A, B = a.split()[:4000], b.split()[:4000]
    sm = difflib.SequenceMatcher(None, A, B, autojunk=False)
    cikti = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        onc = " ".join(A[max(0, i1 - baglam):i1])
        cikti.append(f"({tag}) ...{onc} **[A: {' '.join(A[i1:i2])[:160]}]** **[B: {' '.join(B[j1:j2])[:160]}]**")
        if len(cikti) >= maks:
            break
    return cikti


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=30, help="elle incelenecek çift sayısı")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--esikler", default="0.75,0.8,0.83,0.85,0.9,0.95")
    a = ap.parse_args()

    cfg = load_config()
    root = HERE.parent
    rep = root / cfg["paths"]["reports"]
    filt = root / "data" / "filtered" / "yargitay_filtered.jsonl"
    log_csv = rep / "yargitay_dedup_log.csv"

    sira, metin = [], {}
    for l in open(filt, encoding="utf-8"):
        if l.strip():
            r = json.loads(l)
            sira.append(r["document_id"])
            metin[r["document_id"]] = r["text"]
    with open(log_csv, encoding="utf-8-sig", newline="") as fh:
        satirlar = list(csv.DictReader(fh))
    tam = [r for r in satirlar if "tam" in r["tur"]]
    yakin = [r for r in satirlar if "yak" in r["tur"]]
    print(f"Girdi: {len(sira)} karar | log: {len(tam)} tam kopya, {len(yakin)} yakın kopya")

    # ------------------------------------------------------------ tam kopya kümeleri
    print("\n=== TAM KOPYA kümeleri (en çok kopyası olan kararlar) ===")
    kume = Counter(r["eslesen"] for r in tam)
    print(f"{len(tam)} kopya, {len(kume)} farklı karara denk geliyor")
    for did, c in kume.most_common(5):
        t = metin.get(did, "")
        print(f"  {did}: +{c} kopya, {len(t)} karakter | {kisa(t, 160)}")

    # ------------------------------------------------------------ yakın kopya: gerçek Jaccard
    print("\n=== YAKIN KOPYA çiftlerinin gerçek Jaccard dağılımı ===")
    sh = {}

    def shingle(d):
        if d not in sh:
            sh[d] = dd._shingle_seti(dd._normalize(metin[d]))
        return sh[d]

    cift = []
    for r in yakin:
        x, y = r["document_id"], r["eslesen"]
        if x in metin and y in metin:
            cift.append((jaccard(shingle(x), shingle(y)), x, y))
    js = sorted(c[0] for c in cift)
    if js:
        q = statistics.quantiles(js, n=4) if len(js) > 3 else [js[0], js[len(js) // 2], js[-1]]
        print(f"n={len(js)}  min={js[0]:.3f}  Q1={q[0]:.3f}  medyan={q[1]:.3f}  Q3={q[2]:.3f}  maks={js[-1]:.3f}")
        bins = [(0, 0.8), (0.8, 0.85), (0.85, 0.9), (0.9, 0.95), (0.95, 1.01)]
        for lo, hi in bins:
            print(f"  [{lo:.2f}, {min(hi, 1.0):.2f}{']' if hi > 1 else ')'}: {sum(lo <= j < hi for j in js)}")
        print("  (0.80 altı = LSH'nin tahminle eşleştirdiği ama gerçekte eşiğin altında kalan çiftler)")

    # ------------------------------------------------------------ eşik duyarlılığı
    print("\n=== EŞİK DUYARLILIĞI (simülasyon) ===")
    tam_elenen = {r["document_id"] for r in tam}
    kalan_kayit = [{"document_id": d, "text": metin[d]} for d in sira if d not in tam_elenen]
    log_esik = 0.8
    ozet_json = rep / "dedup_summary.json"
    if ozet_json.exists():
        log_esik = json.load(open(ozet_json, encoding="utf-8")).get("jaccard_esik", 0.8)
    esikler = sorted(set([float(x) for x in a.esikler.split(",")] + [float(log_esik)]))
    sonuc = []
    if hasattr(dd, "yakin_kopya_ele"):
        onbellek = {}
        for esik in esikler:
            _, elenenler = dd.yakin_kopya_ele(kalan_kayit, esik, onbellek=onbellek)
            sonuc.append((esik, len(elenenler)))
            print(f"  eşik {esik:.2f}: {len(elenenler)} yakın kopya elenirdi")
    else:
        print("  UYARI: 05_deduplicate.py eski sürüm (yakin_kopya_ele yok); simülasyon atlandı.")
    with open(rep / "dedup_esik_duyarliligi.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["esik", "elenen_yakin_kopya"])
        w.writerows(sonuc)
    sim = dict(sonuc).get(float(log_esik))
    if sim is not None:
        durum = "birebir uyuyor" if sim == len(yakin) else f"FARKLI (simülasyon {sim}, log {len(yakin)})"
        print(f"  Kontrol: {log_esik:.2f} satırı log'daki {len(yakin)} ile {durum}")

    # ------------------------------------------------------------ elle inceleme örneği
    rnd = random.Random(a.seed)
    cift_sirali = sorted(cift)
    sinir = cift_sirali[:5]  # en düşük benzerlikli 5 çift: asıl tartışmalı olanlar
    kalanlar = cift_sirali[5:]
    secim = sinir + rnd.sample(kalanlar, min(max(a.n - len(sinir), 0), len(kalanlar)))
    with open(rep / "dedup_inceleme.md", "w", encoding="utf-8") as md, \
            open(rep / "dedup_inceleme.csv", "w", encoding="utf-8-sig", newline="") as cs:
        w = csv.writer(cs)
        w.writerow(["no", "elenen_id", "tutulan_id", "jaccard", "gercekten_ayni_mi (E/H)", "not"])
        md.write("# Yakın kopya çiftleri: elle inceleme\n\n"
                 f"{len(secim)} çift: en düşük benzerlikli 5 sınır çifti + rastgele (seed={a.seed}). "
                 "A = elenen karar, B = tutulan karar.\n\n")
        for i, (j, x, y) in enumerate(secim, 1):
            w.writerow([i, x, y, f"{j:.3f}", "", ""])
            md.write(f"## Çift {i}: Jaccard {j:.3f}\n\n- A (elenen): `{x}` ({len(metin[x])} kar.)\n"
                     f"- B (tutulan): `{y}` ({len(metin[y])} kar.)\n\n")
            md.write(f"**A başı:** {kisa(metin[x])}\n\n**B başı:** {kisa(metin[y])}\n\n**Farklı kısımlar:**\n\n")
            f_ = farklar(metin[x], metin[y])
            md.write("\n".join(f"- {s}" for s in f_) if f_ else "- (fark bulunamadı)")
            md.write("\n\n---\n\n")
    print(f"\nYazıldı: reports/dedup_inceleme.md, dedup_inceleme.csv ({len(secim)} çift), dedup_esik_duyarliligi.csv")


if __name__ == "__main__":
    main()