#!/usr/bin/env python
"""30_instruction_kalite_ornek.py - instruction manuel kalite kontrolü için örnekleme + rapor.

Girdi: data/final/instruction_v1.0.jsonl. Küçük kategorilerden sabit kota (kapsam_disi 20,
senaryo_analiz 15, karar_ozet 15, sure_sayi_kosul 35, diğerleri en az 10), kalanı tüm havuzdan
rastgele. Her satıra kaynak dokümandan bir kesit eklenir (cevaptaki sayıların geçtiği yer; yoksa
metnin başı). SET DONDURULDUKTAN SONRA çalıştır. Veriyi DEĞİŞTİRMEZ.

Adım 1 (örnek üret):   python scripts/30_instruction_kalite_ornek.py
   -> reports/instruction_kalite_ornek.csv   (var olanın üzerine yazmaz; --force ile yazar)
Adım 2 (CSV'yi doldur): talimat_anlasilir, cevap_karsiliyor, kaynakla_tutarli, tur_dogru, dil_uygun
   sütunlarına E / H yaz (kapsam_disi'nde kaynakla_tutarli için "-" yaz). Hata varsa hata_turu:
   uydurma_bilgi, kaynakla_celisiyor, talimati_karsilamiyor, yanlis_tur, bozuk_dil, belirsiz_talimat,
   baglam_eksik, kapsam_disi_sinirda, diger
Adım 3 (oranlar):      python scripts/30_instruction_kalite_ornek.py --rapor
   -> ekrana yazar + reports/instruction_kalite_ozet.md

Önce hataları CSV'ye işle, sonra sil/düzelt: raporlanacak olan ilk ölçümdür.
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

CIKTI = "instruction_kalite_ornek.csv"
OZET = "instruction_kalite_ozet.md"
KONTROLLER = ["talimat_anlasilir", "cevap_karsiliyor", "kaynakla_tutarli", "tur_dogru", "dil_uygun"]
SABIT_KOTA = {"kapsam_disi": 20, "senaryo_analiz": 15, "karar_ozet": 15, "sure_sayi_kosul": 35}
DIGER_MIN = 10


def tek_satir(s):
    return re.sub(r"\s+", " ", s or "").strip()


def corpus_metinleri(final, idler):
    parcalar = defaultdict(list)
    for split in ("train", "validation", "test"):
        f = final / f"{split}.jsonl"
        if not f.exists():
            continue
        for l in open(f, encoding="utf-8"):
            if not l.strip():
                continue
            r = json.loads(l)
            base = r["document_id"].split("_chunk")[0]
            if base in idler:
                m = re.search(r"_chunk(\d+)", r["document_id"])
                parcalar[base].append((int(m.group(1)) if m else 0, r.get("text", "")))
    return {k: "\n\n".join(t for _, t in sorted(v)) for k, v in parcalar.items()}


def kesit(cevap, metin, w=220):
    if not metin:
        return "(kaynak metin bulunamadı)"
    par = []
    for tok in re.findall(r"\d[\d.,/]*\d", cevap):
        if len(re.sub(r"\D", "", tok)) < 2:
            continue
        i = metin.find(tok)
        if i >= 0:
            par.append("…" + tek_satir(metin[max(0, i - w):i + len(tok) + w]) + "…")
        if len(par) >= 2:
            break
    if not par:
        par.append(tek_satir(metin[:700]) + "…")
    return " || ".join(par)


def ornekle(kayitlar, n, seed):
    rnd = random.Random(seed)
    kat = defaultdict(list)
    for r in kayitlar:
        kat[r["task_type"]].append(r)
    secilen = {}
    for c, lst in sorted(kat.items()):
        for r in rnd.sample(lst, min(SABIT_KOTA.get(c, DIGER_MIN), len(lst))):
            secilen[r["id"]] = r
    havuz = [r for r in kayitlar if r["id"] not in secilen]
    eksik = n - len(secilen)
    if eksik > 0:
        for r in rnd.sample(havuz, min(eksik, len(havuz))):
            secilen[r["id"]] = r
    return sorted(secilen.values(), key=lambda r: (r["task_type"], r["source_document"], r["id"]))


def uret(a, final, rep):
    hedef = rep / CIKTI
    if hedef.exists() and not a.force:
        print(f"{hedef} zaten var, üzerine yazmıyorum (doldurduğun işaretler kaybolmasın). --force ile yazılır.")
        return
    kayitlar = [json.loads(l) for l in open(final / "instruction_v1.0.jsonl", encoding="utf-8") if l.strip()]
    secilen = ornekle(kayitlar, a.n, a.seed)
    metin = corpus_metinleri(final, {r["source_document"] for r in secilen if r["task_type"] != "kapsam_disi"})
    rep.mkdir(parents=True, exist_ok=True)
    with open(hedef, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "task_type", "split", "source_document", "flags", "baglam_eklendi", "talimat", "cevap",
                    "kaynak_kesit", *KONTROLLER, "hata_turu", "not"])
        for r in secilen:
            talimat = r.get("instruction_orijinal") or r["instruction"]
            kes = "(kapsam_disi: kaynak gerekmez)" if r["task_type"] == "kapsam_disi" else \
                kesit(r["response"], metin.get(r["source_document"], ""))
            w.writerow([r["id"], r["task_type"], r["split"], r["source_document"], ",".join(r.get("flags", [])),
                        "E" if r.get("baglam_eklendi") else "", tek_satir(talimat), tek_satir(r["response"]),
                        kes, "", "", "", "", "", "", ""])
    print(f"{len(secilen)} örnek -> {hedef}")
    print("Kategori dağılımı:", dict(Counter(r["task_type"] for r in secilen)))
    print("Not: 'talimat' sütununda bağlamsız (orijinal) talimat görünür; baglam_eklendi=E ise modele metin de verilmiştir.")


def deger(v):
    v = (v or "").strip().upper()
    return {"E": "E", "EVET": "E", "H": "H", "HAYIR": "H", "-": "-"}.get(v)


def oran(e, n):
    return f"%{100 * e / n:.1f}".replace(".", ",") if n else "-"


def rapor(rep):
    yol = rep / CIKTI
    if not yol.exists():
        print(f"{yol} yok. Önce örnek üret.")
        return
    satirlar = list(csv.DictReader(open(yol, encoding="utf-8-sig")))
    gecersiz = [r["id"] for r in satirlar if any(deger(r[k]) is None for k in KONTROLLER)]
    dolu = [r for r in satirlar if r["id"] not in set(gecersiz)]
    L = ["# Instruction manuel kalite kontrolü (ilk ölçüm)\n",
         f"- Örneklenen: {len(satirlar)} | doldurulmuş: {len(dolu)}"]
    if gecersiz:
        L.append(f"- UYARI: {len(gecersiz)} satırda E/H/- dışında ya da boş değer var, hesaba katılmadı. İlk 5: {gecersiz[:5]}")

    def hucre(rs, k):
        gecerli = [r for r in rs if deger(r[k]) in ("E", "H")]
        e = sum(deger(r[k]) == "E" for r in gecerli)
        return e, len(gecerli)

    L.append("\n## Genel başarı\n\n| Kontrol | Başarılı | Oran |\n|---|---|---|")
    for k in KONTROLLER:
        e, n = hucre(dolu, k)
        L.append(f"| {k} | {e}/{n} | {oran(e, n)} |")
    tam = sum(all(deger(r[k]) in ("E", "-") for k in KONTROLLER) for r in dolu)
    L.append(f"| **hepsi E (örnek bazında)** | {tam}/{len(dolu)} | {oran(tam, len(dolu))} |")

    L.append("\n## Kategoriye göre başarı\n\n| Kategori | n | " + " | ".join(KONTROLLER) + " |\n|---|---|" + "---|" * len(KONTROLLER))
    kat = defaultdict(list)
    for r in dolu:
        kat[r["task_type"]].append(r)
    riskli = []
    for c, rs in sorted(kat.items()):
        h = []
        for k in KONTROLLER:
            e, n = hucre(rs, k)
            h.append(f"{e}/{n} ({oran(e, n)})" if n else "-")
            if n >= 5 and (n - e) / n > 0.10:
                riskli.append(f"{c}/{k} (%{100 * (n - e) / n:.0f} hata)")
        L.append(f"| {c} | {len(rs)} | " + " | ".join(h) + " |")
    if riskli:
        L.append("\n**Hata oranı %10'u aşan kategori/kontrol:** " + ", ".join(riskli) +
                 "  -> bu kategorinin tamamını gözden geçir (rehber kuralı).")

    ht = Counter()
    for r in dolu:
        for t in re.split(r"[,;|]", r["hata_turu"] or ""):
            if t.strip():
                ht[t.strip().lower()] += 1
    L.append("\n## Hata türleri (örnek sayısı)\n")
    L += [f"- {t}: {n}" for t, n in ht.most_common()] or ["- hata etiketi girilmemiş"]
    hatali = [r["id"] for r in dolu if any(deger(r[k]) == "H" for k in KONTROLLER)]
    L.append(f"\n## En az bir H alan örnekler ({len(hatali)})\n\nSilinecekler/düzeltilecekler için id listesi: {', '.join(hatali)}")
    (rep / OZET).write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    print(f"\nYazıldı: {rep / OZET}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=180)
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