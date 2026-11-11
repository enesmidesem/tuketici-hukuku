"""
02_extract.py — ham veriden düz metin çıkarır, data/extracted altına yazar.
Henüz TEMİZLEME yapmaz (header/footer/whitespace) — o 03_clean.py'nin işi.

PDF kaynakları (hepsi aynı mantıkla işlenir): mevzuat, aym, higm, tbmm
  - Belge listesi config.yaml'dan gelir. Config'te olup klasörde olmayan PDF "missing_file" diye
    raporlanır (sessizce atlanmaz); klasörde olup config'te olmayan dosya için uyarı verilir.
  - TBMM belgelerinde kapak/imza sayfaları config'teki skip_first_pages / skip_last_pages ile atlanır.
    Bu değer yazılmamış TBMM belgesi İŞLENMEZ. "GENEL GEREKÇE" başlığının bulunduğu sayfa, yazılan
    değerle karşılaştırılır; uyuşmazlık varsa uyarı verilir. Ayrıca her TBMM belgesi için başlık
    haritası (GENEL GEREKÇE / MADDE GEREKÇELERİ / MUHALEFET ŞERHİ / KARŞILAŞTIRMA hangi sayfada)
    ve "tüketici/6502 geçen sayfa sayısı" loglanır -- torba kanun teklifi mi, konuya özgü mü anlamak için.
  - Her belge reports/pdf_manifest.csv'ye yazılır (06_split metadata'yı oradan okuyacak).

Tablo notu: Çizgisiz (borderless) tabloların otomatik rekonstrüksiyonu güvenilmez bulundu; düz metin
çıkarılır, tablo gibi görünen sayfalar reports/tablo_supheli_sayfalar.csv'ye yazılır (elle kontrol için).

Kullanım:
  python scripts/02_extract.py pdf        # mevzuat + aym + higm + tbmm
  python scripts/02_extract.py tbmm       # tek kaynak (mevzuat | aym | higm | tbmm)
  python scripts/02_extract.py yargitay
  python scripts/02_extract.py all
Seçenek: --force (cache'i yok say, hepsini yeniden çıkar)
"""
import argparse
import csv
import json
import re
from collections import Counter

import pdfplumber

from common import get_logger, load_config, yol

# Bir sayfada satırların bu orandan fazlası kısaysa (< KISA_SATIR_ESIGI karakter),
# o sayfa "tablo şüpheli" sayılır (elle kontrol için raporlanır).
KISA_SATIR_ESIGI = 25
KISA_SATIR_ORANI_ESIGI = 0.5
MIN_SATIR_SAYISI = 10  # bundan az satırı olan sayfalar için oran güvenilmez
KISA_SAYFA_ESIGI = 150  # tutulan sayfada bundan az karakter: boş sayfa / başarısız OCR şüphesi

PDF_KAYNAKLARI = {
    "mevzuat": dict(ham="data/raw/mevzuat", tur="mevzuat", kaynak="mevzuat_gov_tr"),
    "aym": dict(ham="data/raw/aym", tur="aym_karari", kaynak="aym_norm_denetimi"),
    "higm": dict(ham="data/raw/higm", tur="higm_karari", kaynak="higm_adalet_gov_tr"),
    "tbmm": dict(ham="data/raw/tbmm", tur="kanun_gerekcesi", kaynak="tbmm"),
}

# TBMM belgelerinde bölüm başlıkları (taranmış/OCR metinde aranır, satırın tamamı başlık olmalı)
BASLIKLAR = {
    "genel_gerekce": re.compile(r"^\s*GENEL\s+GEREK[ÇC]E\s*$", re.MULTILINE),
    "madde_gerekceleri": re.compile(r"^\s*MADDE\s+GEREK[ÇC]EL[Eİ]R[İI]\s*$", re.MULTILINE),
    "muhalefet": re.compile(r"MUHALEFET\s+[ŞS]ERH[İI]"),
    "karsilastirma": re.compile(r"KAR[ŞS]ILA[ŞS]TIRMA|KABUL\s+ETT[İI][ĞG][İI]\s+MET[İI]N"),
}
TUKETICI_RX = re.compile(r"6502|4077|[Tt]üketici|TÜKETİCİ")

MANIFEST_YOLU = "reports/pdf_manifest.csv"
MANIFEST_ALANLARI = [
    "doc_id", "kaynak", "document_type", "source", "title", "esas_no", "karar_no", "karar_tarihi",
    "skip_first", "skip_last", "page_count", "kept_pages", "kisa_sayfa", "tuketici_sayfa",
    "char_count", "status",
]
LOG_ALANLARI = ["doc_id", "pdf_path", "txt_path", "page_count", "kept_pages", "char_count", "status"]


def _tablo_suphesi_var_mi(sayfa_metni: str) -> bool:
    satirlar = [s.strip() for s in sayfa_metni.split("\n") if s.strip()]
    if len(satirlar) < MIN_SATIR_SAYISI:
        return False
    kisa_sayisi = sum(1 for s in satirlar if len(s) < KISA_SATIR_ESIGI)
    return (kisa_sayisi / len(satirlar)) > KISA_SATIR_ORANI_ESIGI


def _sayfalari_oku(pdf_yolu):
    with pdfplumber.open(pdf_yolu) as pdf:
        return [s.extract_text(x_tolerance=1) or "" for s in pdf.pages]


def _manifest_oku():
    p = yol(MANIFEST_YOLU)
    if not p.exists():
        return {}
    with open(p, encoding="utf-8") as f:
        return {r["doc_id"]: r for r in csv.DictReader(f)}


def _manifest_yaz(manifest):
    with open(yol(MANIFEST_YOLU), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=MANIFEST_ALANLARI, extrasaction="ignore")
        w.writeheader()
        w.writerows(manifest[k] for k in sorted(manifest))


def _tbmm_kontrol(doc_id, sayfalar, bas, log):
    """Başlık haritasını loglar; GENEL GEREKÇE sayfasını config'teki atlama değeriyle karşılaştırır."""
    harita = {ad: [i + 1 for i, t in enumerate(sayfalar) if rx.search(t)] for ad, rx in BASLIKLAR.items()}
    log.info("  %s başlık haritası (sayfa no): %s", doc_id, harita)
    gg = harita["genel_gerekce"]
    if not gg:
        log.warning("  %s: 'GENEL GEREKÇE' başlığı bulunamadı, skip_first_pages=%d doğrulanamadı", doc_id, bas)
    elif gg[0] != bas + 1:
        log.warning("  %s: GENEL GEREKÇE %d. sayfada ama skip_first_pages=%d (beklenen başlangıç %d. sayfa). KONTROL ET!",
                    doc_id, gg[0], bas, bas + 1)


def pdf_extract(ad, cfg, log, manifest, force=False):
    k = PDF_KAYNAKLARI[ad]
    ham = yol(k["ham"], dizin=True)
    hedef = yol(f"data/extracted/{ad}", dizin=True)
    belgeler = cfg[ad]["documents"]
    sonuc, tablo_supheli = [], []

    for d in belgeler:
        doc_id = d["id"]
        pdf_yolu = ham / f"{doc_id}.pdf"
        txt_yolu = hedef / f"{doc_id}.txt"
        bas, son = int(d.get("skip_first_pages", 0)), int(d.get("skip_last_pages", 0))
        satir = dict(doc_id=doc_id, pdf_path=str(pdf_yolu), txt_path=str(txt_yolu),
                     page_count="", kept_pages="", char_count="", status="")
        mid = f"{ad}:{doc_id}"
        mrow = dict(doc_id=mid, kaynak=ad, document_type=k["tur"], source=k["kaynak"],
                    title=d.get("title", ""), esas_no=d.get("esas_no", ""), karar_no=d.get("karar_no", ""),
                    karar_tarihi=d.get("karar_tarihi", ""), skip_first=bas, skip_last=son,
                    page_count="", kept_pages="", kisa_sayfa="", tuketici_sayfa="", char_count="", status="")
        try:
            if d.get("ext", "pdf") != "pdf":
                satir["status"] = "not_pdf"
            elif ad == "tbmm" and "skip_first_pages" not in d:
                satir["status"] = "skipped_no_page_config"
            elif not pdf_yolu.exists():
                satir["status"] = "missing_file"
            else:
                onceki = manifest.get(mid, {})
                ayni_ayar = onceki.get("skip_first") == str(bas) and onceki.get("skip_last") == str(son)
                if (txt_yolu.exists() and not force and ayni_ayar
                        and onceki.get("status") in ("ok", "ok_cached")):
                    metin = txt_yolu.read_text(encoding="utf-8")
                    satir.update(status="ok_cached", page_count=onceki.get("page_count", ""),
                                 kept_pages=onceki.get("kept_pages", ""), char_count=len(metin))
                    mrow.update({a: onceki.get(a, "") for a in ("page_count", "kept_pages", "kisa_sayfa", "tuketici_sayfa")})
                    mrow["char_count"] = len(metin)
                else:
                    sayfalar = _sayfalari_oku(pdf_yolu)
                    toplam = len(sayfalar)
                    if bas + son >= toplam:
                        satir["status"] = "page_skip_exceeds_total"
                        satir["page_count"] = toplam
                    else:
                        if ad == "tbmm":
                            _tbmm_kontrol(doc_id, sayfalar, bas, log)
                        kalan = sayfalar[bas: toplam - son]
                        for i, t in enumerate(kalan, start=bas + 1):
                            if _tablo_suphesi_var_mi(t):
                                tablo_supheli.append(dict(kaynak=ad, doc_id=doc_id, sayfa_no=i))
                        metin = "\n\f\n".join(kalan).strip()
                        kisa = sum(1 for t in kalan if len(t.strip()) < KISA_SAYFA_ESIGI)
                        tuk = sum(1 for t in kalan if TUKETICI_RX.search(t))
                        satir.update(page_count=toplam, kept_pages=len(kalan))
                        mrow.update(page_count=toplam, kept_pages=len(kalan), kisa_sayfa=kisa,
                                    tuketici_sayfa=tuk, char_count=len(metin))
                        if len(metin) < 200:
                            satir["status"] = "too_short_or_empty"  # muhtemelen metin katmanı yok (OCR gerekli)
                        else:
                            txt_yolu.write_text(metin, encoding="utf-8")
                            satir.update(status="ok", char_count=len(metin))
                        if ad == "tbmm":
                            log.info("  %s: %d sayfadan %d tutuldu; tüketici/6502 geçen sayfa: %d; kısa sayfa: %d",
                                     doc_id, toplam, len(kalan), tuk, kisa)
        except Exception as e:
            satir["status"] = f"error:{type(e).__name__}:{e}"

        mrow["status"] = satir["status"]
        if not satir["status"].startswith("ok") and txt_yolu.exists():
            txt_yolu.unlink()  # eski çıktı kalırsa sonraki aşamalar sessizce kullanır
            log.warning("  %s: başarısız durumda eski çıktı silindi: %s", doc_id, txt_yolu.name)
        manifest[mid] = mrow
        log.info("%-8s %-40s %-24s %s karakter", ad, doc_id, satir["status"], satir["char_count"])
        sonuc.append(satir)

    # config'te karşılığı olmayan dosyalar (ör. aynı belgenin elle indirilmiş başka formatı)
    beklenen = {f'{d["id"]}.pdf' for d in belgeler}
    for p in sorted(ham.iterdir()):
        if p.is_file() and not p.name.startswith(".") and p.name not in beklenen:
            log.warning("%s: config'te karşılığı olmayan dosya (İŞLENMEYECEK): %s", ad, p.name)

    csv_yolu = yol(f"reports/{ad}_extract_log.csv")
    with open(csv_yolu, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=LOG_ALANLARI)
        w.writeheader()
        w.writerows(sonuc)
    basarisiz = [s for s in sonuc if not s["status"].startswith("ok")]
    log.info("%s extract: %d/%d başarılı. Durumlar: %s. Log: %s", ad, len(sonuc) - len(basarisiz), len(sonuc),
             dict(Counter(s["status"] for s in sonuc)), csv_yolu)
    for s in basarisiz:
        log.warning("  BAŞARISIZ %s -> %s", s["doc_id"], s["status"])
    json.dump(dict(toplam=len(sonuc), basarili=len(sonuc) - len(basarisiz)),
              open(yol(f"reports/extract_summary_{ad}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    return tablo_supheli


def _tablo_raporu_yaz(secilen, yeni, log):
    p = yol("reports/tablo_supheli_sayfalar.csv")
    eski = []
    if p.exists():
        with open(p, encoding="utf-8") as f:
            eski = [r for r in csv.DictReader(f) if (r.get("kaynak") or "mevzuat") not in secilen]
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["kaynak", "doc_id", "sayfa_no"], extrasaction="ignore")
        w.writeheader()
        w.writerows(eski + yeni)
    if yeni:
        log.warning("%d sayfa tablo şüpheli (otomatik çıkarma güvenilmez, elle kontrol et): %s", len(yeni), p)
        for kaynak, doc in sorted({(t["kaynak"], t["doc_id"]) for t in yeni}):
            log.warning("  %s/%s -> sayfa(lar): %s", kaynak, doc,
                        [t["sayfa_no"] for t in yeni if t["kaynak"] == kaynak and t["doc_id"] == doc])


# ---------------------------------------------------------------- Yargıtay
def _govde(text: str) -> str:
    return text.split("İçtihat Metni", 1)[-1].strip()


def yargitay_extract(cfg, log):
    y = cfg["yargitay"]
    kaynak = yol(y["output"])
    hedef = yol("data/extracted/yargitay_extracted.jsonl")
    sayac = Counter()
    with open(kaynak, encoding="utf-8") as fin, open(hedef, "w", encoding="utf-8") as fout:
        for satir in fin:
            row = json.loads(satir)
            g = _govde(row.get("text", ""))
            if len(g) < 200:
                sayac["too_short_after_extract"] += 1
                continue
            kayit = dict(
                document_id=row.get("id"), source="yargitay_hf",
                court=row.get("court"), esas_no=row.get("esas_no"), karar_no=row.get("karar_no"),
                karar_tarihi=row.get("karar_tarihi"), year=row.get("year"),
                language="tr", document_type="yargitay_karari",
                char_count=len(g), text=g,
            )
            fout.write(json.dumps(kayit, ensure_ascii=False) + "\n")
            sayac["ok"] += 1
    log.info("Yargıtay extract: %s -> %s", dict(sayac), hedef)
    json.dump(dict(sayac), open(yol("reports/extract_summary_yargitay.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("komut", choices=list(PDF_KAYNAKLARI) + ["pdf", "yargitay", "all"])
    ap.add_argument("--config")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    cfg, log = load_config(a.config), get_logger("02_extract")

    if a.komut in ("pdf", "all"):
        secilen = list(PDF_KAYNAKLARI)
    else:
        secilen = [a.komut] if a.komut in PDF_KAYNAKLARI else []
    if secilen:
        manifest = _manifest_oku()
        yeni_tablo = []
        for ad in secilen:
            yeni_tablo += pdf_extract(ad, cfg, log, manifest, a.force)
        _manifest_yaz(manifest)
        _tablo_raporu_yaz(secilen, yeni_tablo, log)
    if a.komut in ("yargitay", "all"):
        yargitay_extract(cfg, log)


if __name__ == "__main__":
    main()