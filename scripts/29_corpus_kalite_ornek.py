#!/usr/bin/env python
"""29_corpus_kalite_ornek.py - corpus manuel kalite kontrolü için örnekleme + rapor.

Doküman düzeyinde sabit seed'li örnekleme yapar; her kaynaktan en az --min-kaynak doküman alır,
kalanı tüm havuzdan rastgele (kaynak büyüklüğüyle orantılı) tamamlar. Veriyi DEĞİŞTİRMEZ.

Adım 1 (örnek üret):   python scripts/29_corpus_kalite_ornek.py
   -> reports/corpus_kalite_ornek.csv   (var olan dosyanın üzerine yazmaz; --force ile yazar)
Adım 2 (CSV'yi doldur): okunabilir, domain, header_temiz, metadata sütunlarına E veya H yaz.
   Hata varsa hata_turu'na etiket yaz (virgülle ayır): bozuk_karakter, kalinti_baslik, alan_disi,
   yanlis_subtopic, tekrar, pii_kalinti, kesik_metin, tablo_bozuk, yanlis_metadata, diger
Adım 3 (oranlar):      python scripts/29_corpus_kalite_ornek.py --rapor
   -> ekrana yazar + reports/corpus_kalite_ozet.md

Önce hataları CSV'ye işle, sonra düzelt: raporlanacak olan ilk ölçümdür.
"""
import argparse
import csv
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import load_config  # noqa: E402

CIKTI = "corpus_kalite_ornek.csv"
OZET = "corpus_kalite_ozet.md"
KONTROLLER = ["okunabilir", "domain", "header_temiz", "metadata"]
META_ALANLARI = ["title", "url", "subtopic", "publication_year", "language_detected", "char_count"]


def chunk_no(did):
    m = re.search(r"_chunk(\d+)", did)
    return int(m.group(1)) if m else 0


def tek_satir(s):
    return re.sub(r"\s+", " ", s).strip()


def dokumanlari_yukle(final):
    docs = {}
    for split in ("train", "validation", "test"):
        f = final / f"{split}.jsonl"
        if not f.exists():
            continue
        for l in open(f, encoding="utf-8"):
            if not l.strip():
                continue
            r = json.loads(l)
            base = r["document_id"].split("_chunk")[0]
            e = docs.setdefault(base, {"split": split, "source": r.get("source", "?"), "meta": {}, "parcalar": []})
            e["parcalar"].append((chunk_no(r["document_id"]), r.get("text", "")))
            for k in META_ALANLARI:
                if k not in e["meta"] and r.get(k) is not None:
                    e["meta"][k] = r[k]
    return docs


def ornekle(docs, n, min_kaynak, seed):
    rnd = random.Random(seed)
    kaynaklar = defaultdict(list)
    for did, e in sorted(docs.items()):
        kaynaklar[e["source"]].append(did)
    secilen = set()
    for s, lst in sorted(kaynaklar.items()):
        secilen.update(rnd.sample(lst, min(min_kaynak, len(lst))))
    havuz = sorted(set(docs) - secilen)
    eksik = n - len(secilen)
    if eksik > 0:
        secilen.update(rnd.sample(havuz, min(eksik, len(havuz))))
    return sorted(secilen, key=lambda d: (docs[d]["source"], d))


def uret(a, final, rep):
    hedef = rep / CIKTI
    if hedef.exists() and not a.force:
        print(f"{hedef} zaten var, üzerine yazmıyorum (doldurduğun işaretler kaybolmasın). --force ile yazılır.")
        return
    docs = dokumanlari_yukle(final)
    secilen = ornekle(docs, a.n, a.min_kaynak, a.seed)
    rep.mkdir(parents=True, exist_ok=True)
    with open(hedef, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["document_id", "kaynak", "split", "chunk_sayisi", "title", "url", "subtopic",
                    "publication_year", "language_detected", "karakter", "bas_500", "orta_500", "son_300",
                    *KONTROLLER, "hata_turu", "not"])
        for did in secilen:
            e = docs[did]
            metin = "\n\n".join(t for _, t in sorted(e["parcalar"]))
            m = e["meta"]
            orta = len(metin) // 2
            w.writerow([did, e["source"], e["split"], len(e["parcalar"]), m.get("title", ""), m.get("url", ""),
                        m.get("subtopic", ""), m.get("publication_year", ""), m.get("language_detected", ""),
                        len(metin), tek_satir(metin[:500]), tek_satir(metin[max(0, orta - 250):orta + 250]),
                        tek_satir(metin[-300:]), "", "", "", "", "", ""])
    sy = Counter(docs[d]["source"] for d in secilen)
    print(f"{len(secilen)} doküman örneklendi (havuz: {len(docs)}) -> {hedef}")
    print("Kaynak dağılımı:", dict(sy))
    print("Not: bas/orta/son kesitleri yetmezse dokümanı data/final/*.jsonl içinde document_id ile aç.")


def deger(v):
    v = (v or "").strip().upper()
    if v in ("E", "EVET"):
        return "E"
    if v in ("H", "HAYIR"):
        return "H"
    return None


def oran(e, n):
    return f"%{100 * e / n:.1f}".replace(".", ",") if n else "-"


def rapor(rep):
    yol = rep / CIKTI
    if not yol.exists():
        print(f"{yol} yok. Önce örnek üret.")
        return
    satirlar = list(csv.DictReader(open(yol, encoding="utf-8-sig")))
    eksik = [r["document_id"] for r in satirlar if any(deger(r[k]) is None for k in KONTROLLER)]
    dolu = [r for r in satirlar if r["document_id"] not in set(eksik)]
    L = [f"# Corpus manuel kalite kontrolü\n", f"- Örneklenen doküman: {len(satirlar)} | doldurulmuş: {len(dolu)}"]
    if eksik:
        L.append(f"- UYARI: {len(eksik)} satır eksik/geçersiz işaretli (E/H dışında), hesaba katılmadı. İlk 5: {eksik[:5]}")
    L.append("\n## Genel başarı\n\n| Kontrol | Başarılı | Oran |\n|---|---|---|")
    for k in KONTROLLER:
        e = sum(deger(r[k]) == "E" for r in dolu)
        L.append(f"| {k} | {e}/{len(dolu)} | {oran(e, len(dolu))} |")
    tam = sum(all(deger(r[k]) == "E" for k in KONTROLLER) for r in dolu)
    L.append(f"| **hepsi E (örnek bazında)** | {tam}/{len(dolu)} | {oran(tam, len(dolu))} |")

    L.append("\n## Kaynağa göre başarı\n\n| Kaynak | n | " + " | ".join(KONTROLLER) + " |\n|---|---|" + "---|" * len(KONTROLLER))
    kaynak = defaultdict(list)
    for r in dolu:
        kaynak[r["kaynak"]].append(r)
    riskli = []
    for s, rs in sorted(kaynak.items()):
        hucre = []
        for k in KONTROLLER:
            e = sum(deger(r[k]) == "E" for r in rs)
            hucre.append(f"{e}/{len(rs)} ({oran(e, len(rs))})")
            if len(rs) >= 5 and (len(rs) - e) / len(rs) > 0.10:
                riskli.append(f"{s}/{k} (%{100 * (len(rs) - e) / len(rs):.0f} hata)")
        L.append(f"| {s} | {len(rs)} | " + " | ".join(hucre) + " |")
    if riskli:
        L.append("\n**Hata oranı %10'u aşan kaynak/kontrol:** " + ", ".join(riskli) + "  -> bu kaynak için `03_clean.py` kurallarını gözden geçir.")

    ht = Counter()
    for r in dolu:
        for t in re.split(r"[,;|]", r["hata_turu"] or ""):
            if t.strip():
                ht[t.strip().lower()] += 1
    L.append("\n## Hata türleri (doküman sayısı)\n")
    L += [f"- {t}: {n}" for t, n in ht.most_common()] or ["- hata etiketi girilmemiş"]
    (rep / OZET).write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    print(f"\nYazıldı: {rep / OZET}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=150)
    ap.add_argument("--min-kaynak", type=int, default=10)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--rapor", action="store_true")
    a = ap.parse_args()
    cfg = load_config()
    root = Path(__file__).resolve().parent.parent
    final, rep = root / cfg["paths"]["final"], root / cfg["paths"]["reports"]
    rapor(rep) if a.rapor else uret(a, final, rep)


if __name__ == "__main__":
    main()