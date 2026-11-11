"""
01_download.py — ham veriyi indirir ve DEĞİŞTİRMEDEN data/raw altına koyar.

Kullanım (proje kök klasöründen):
  python scripts/01_download.py mevzuat    # 6502 + ikincil mevzuat + kılavuz (birkaç dakika)
  python scripts/01_download.py yargitay   # Yargıtay taraması (~1 saat; kesilirse aynı komutla devam eder)
  python scripts/01_download.py aym        # [YENİ] AYM kararlarını indirir
  python scripts/01_download.py higm       # [YENİ] HİGM kararlarını indirir
  python scripts/01_download.py tbmm       # [YENİ] TBMM dosyalarının yerinde olduğunu doğrular
  python scripts/01_download.py sources    # reports/sources.csv üretir (vize teslimi #1)
  python scripts/01_download.py all        # Tüm işlemleri sırayla çalıştırır
  
Seçenekler: --config dosya.yaml   --force (var olanı yeniden indir)   --restart (Yargıtay taramasını sıfırdan başlat)

Eleme nedenleri sessizce atılmaz: Yargıtay taramasında her kararın NEDEN alınmadığı
sayılır ve reports/yargitay_scan_stats.json içine yazılır (vize rehberi bölüm 12).
"""
import argparse
import csv
import datetime
import hashlib
import json
import os
import re
import time
from collections import Counter

import requests

from common import get_logger, load_config, sha256_bytes, yol

BUGUN = datetime.date.today().isoformat()


# ---------------------------------------------------------------- mevzuat
def _gecerli_icerik(veri: bytes, ext: str) -> bool:
    if ext == "pdf":
        return veri[:4] == b"%PDF"
    if ext == "docx":
        return veri[:2] == b"PK"
    return len(veri) > 0


def mevzuat(cfg, log, force=False):
    m = cfg["mevzuat"]
    hedef = yol("data/raw/mevzuat", dizin=True)
    sonuc = []
    oturum = requests.Session()
    oturum.headers["User-Agent"] = "bitirme-projesi-veri-toplama (akademik; iletisim: ogrenci)"
    for d in m["documents"]:
        ext = d.get("ext", "pdf")
        url = d.get("url") or f'{m["base_url"]}/{d["tur"]}.{d["tertip"]}.{d["mevzuat_no"]}.pdf'
        sayfa = (
            m["page_url"].format(no=d["mevzuat_no"], tur=d["tur"], tertip=d["tertip"]) if "mevzuat_no" in d else url
        )
        dosya = hedef / f'{d["id"]}.{ext}'
        satir = dict(
            access_date=BUGUN, doc_id=d["id"], title=d["title"], kind=d["kind"],
            url=url, page_url=sayfa, status="", http_status="", bytes="", sha256="", path=str(dosya),
        )
        try:
            if dosya.exists() and not force:
                veri = dosya.read_bytes()
                satir.update(status="ok_cached", bytes=len(veri), sha256=sha256_bytes(veri))
            else:
                r = oturum.get(url, timeout=m["timeout_seconds"])
                satir["http_status"] = r.status_code
                if r.status_code != 200:
                    satir["status"] = f"http_{r.status_code}"
                elif not _gecerli_icerik(r.content, ext):
                    satir["status"] = "invalid_content"  # HTML hata sayfası vb.
                else:
                    dosya.write_bytes(r.content)
                    satir.update(status="ok", bytes=len(r.content), sha256=sha256_bytes(r.content))
                time.sleep(m["delay_seconds"])
        except requests.RequestException as e:
            satir["status"] = f"error:{type(e).__name__}"
        log.info("%-28s %s", d["id"], satir["status"])
        sonuc.append(satir)

    csv_yolu = yol("reports/mevzuat_download_log.csv")
    with open(csv_yolu, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(sonuc[0].keys()))
        w.writeheader()
        w.writerows(sonuc)
    ok = sum(1 for s in sonuc if s["status"].startswith("ok"))
    log.info("Mevzuat: %d/%d doküman indirildi. Log: %s", ok, len(sonuc), csv_yolu)
    basarisiz = [s for s in sonuc if not s["status"].startswith("ok")]
    if basarisiz:
        log.warning("İndirilemeyenler (sayfadan elle indirip data/raw/mevzuat/<id>.pdf olarak koy):")
        for s in basarisiz:
            log.warning("  %s -> %s", s["doc_id"], s["page_url"])

# ---------------------------------------------------------------- Yargıtay
def _govde(text: str) -> str:
    return text.split("İçtihat Metni", 1)[-1]


def yargitay(cfg, log, restart=False):
    from datasets import load_dataset  

    y = cfg["yargitay"]
    cikti, ckpt, stats_yolu = yol(y["output"]), yol(y["checkpoint"]), yol(y["stats"])
    rx = {k: re.compile(v, re.IGNORECASE) for k, v in y["regex"].items()}

    def limit(yil):
        return y["limit_new"] if yil >= y["cutoff_year"] else y["limit_old"]

    if restart:
        for p in (cikti, ckpt):
            if p.exists():
                p.unlink()

    taranan, yil_sayac, nedenler = 0, Counter(), Counter()
    if ckpt.exists():
        c = json.loads(ckpt.read_text(encoding="utf-8"))
        if c.get("tamamlandi"):
            log.info("Tarama daha önce tamamlanmış (%d karar tarandı). Yeniden için --restart kullan.", c["taranan"])
            return
        taranan = c["taranan"]
        yil_sayac = Counter({int(k): v for k, v in c["yil_sayac"].items()})
        nedenler = Counter(c["nedenler"])
        if cikti.exists():
            os.truncate(cikti, c["dosya_boyutu"])  # checkpoint'ten sonra yarım kalan satırları at
        log.info("Checkpoint bulundu: %d karar taranmış, devam ediliyor.", taranan)

    ds = load_dataset(y["dataset"], y["subset"], split="train", streaming=True)
    if taranan:
        ds = ds.skip(taranan)

    def degerlendir(row):
        """None = tut; aksi halde eleme nedeni (ilk başarısız kontrol)."""
        yil, text = row.get("year"), row.get("text")
        if not text:
            return "missing_text"
        if not yil or yil < y["min_year"]:
            return "year_out_of_range"
        if yil_sayac[yil] >= limit(yil):
            return "year_cap_reached"
        g = _govde(text)
        if len(g) < y["min_body_chars"]:
            return "too_short"
        if not rx["law"].search(g):
            return "no_consumer_law_in_body"
        if rx["procedural"].search(g):
            return "procedural_decision"
        if rx["credit_card_amnesty"].search(g) and "kredi kartı" in g.lower():
            return "credit_card_amnesty_template"
        if not rx["topic"].search(g):
            return "no_consumer_topic"
        return None

    def yaz_stats(tamam=False):
        stats_yolu.write_text(json.dumps({
            "tarih": BUGUN, "tamamlandi": tamam, "taranan": taranan,
            "tutulan": nedenler["kept"], "nedenler": dict(nedenler.most_common()),
            "yil_dagilimi": {str(k): v for k, v in sorted(yil_sayac.items())},
            "parametreler": {k: y[k] for k in ("min_year", "cutoff_year", "limit_new", "limit_old", "min_body_chars")},
            "dataset": y["dataset"],
        }, ensure_ascii=False, indent=2), encoding="utf-8")

    def checkpoint(f, tamam=False):
        f.flush()
        os.fsync(f.fileno())
        ckpt.write_text(json.dumps({
            "taranan": taranan, "yil_sayac": dict(yil_sayac), "nedenler": dict(nedenler),
            "dosya_boyutu": f.tell(), "tamamlandi": tamam,
        }), encoding="utf-8")
        yaz_stats(tamam)

    with open(cikti, "ab") as f:
        for row in ds:
            taranan += 1
            neden = degerlendir(row)
            if neden is None:
                f.write((json.dumps(row, ensure_ascii=False) + "\n").encode("utf-8"))
                yil_sayac[row["year"]] += 1
                nedenler["kept"] += 1
            else:
                nedenler[neden] += 1
            if taranan % y["checkpoint_every"] == 0:
                checkpoint(f)
                log.info("%d karar tarandı, %d tutuldu", taranan, nedenler["kept"])
        checkpoint(f, tamam=True)

    log.info("Bitti: %d karar tarandı, %d tutuldu.", taranan, nedenler["kept"])
    for k, v in nedenler.most_common():
        log.info("  %-32s %d", k, v)
    log.info("Yıl dağılımı: %s", dict(sorted(yil_sayac.items())))

# ---------------------------------------------------------------- sources.csv
def sources(cfg, log):
    """Vize teslimi #1: kaynak tablosu. Doküman sayıları log/stats dosyalarından gelir."""
    sayilar = {}
    ml = yol("reports/mevzuat_download_log.csv")
    if ml.exists():
        with open(ml, encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        sayilar["mevzuat_gov_tr"] = sum(1 for r in rows if r["status"].startswith("ok") and r["kind"] != "kilavuz")
        sayilar["ticaret_bakanligi_kilavuz"] = sum(1 for r in rows if r["status"].startswith("ok") and r["kind"] == "kilavuz")
    sp = yol(cfg["yargitay"]["stats"])
    if sp.exists():
        sayilar["yargitay_hf"] = json.loads(sp.read_text(encoding="utf-8"))["tutulan"]

    cikti = yol("reports/sources.csv")
    alanlar = ["source_name", "url", "type", "language", "document_count", "access_date", "license", "notes"]
    with open(cikti, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=alanlar)
        w.writeheader()
        for s in cfg["sources"]:
            w.writerow({
                "source_name": s["name"], "url": s["url"], "type": s["type"], "language": s["language"],
                "document_count": sayilar.get(s["name"], ""), "access_date": BUGUN,
                "license": s["license"], "notes": s["notes"],
            })
    log.info("Yazıldı: %s", cikti)

# ---------------------------------------------------------------- AYM
def aym(cfg, log, force=False):
    a = cfg["aym"]
    hedef = yol("data/raw/aym", dizin=True)
    sonuc = []
    oturum = requests.Session()
    oturum.headers["User-Agent"] = "bitirme-projesi-veri-toplama (akademik; iletisim: ogrenci)"
    for d in a["documents"]:
        url = f'{a["base_url"]}/{d["karar_no"].replace("/", "-")}-nrm.pdf'
        dosya = hedef / f'{d["id"]}.pdf'
        satir = dict(
            access_date=BUGUN, doc_id=d["id"], esas_no=d["esas_no"], karar_no=d["karar_no"],
            karar_tarihi=d["karar_tarihi"], url=url, status="", http_status="", bytes="", sha256="", path=str(dosya),
        )
        try:
            if dosya.exists() and not force:
                veri = dosya.read_bytes()
                satir.update(status="ok_cached", bytes=len(veri), sha256=sha256_bytes(veri))
            else:
                r = oturum.get(url, timeout=60)
                satir["http_status"] = r.status_code
                if r.status_code != 200:
                    satir["status"] = f"http_{r.status_code}"
                elif r.content[:4] != b"%PDF":
                    satir["status"] = "invalid_content"
                else:
                    dosya.write_bytes(r.content)
                    satir.update(status="ok", bytes=len(r.content), sha256=sha256_bytes(r.content))
                time.sleep(2)
        except requests.RequestException as e:
            satir["status"] = f"error:{type(e).__name__}"
        log.info("%-16s %s", d["id"], satir["status"])
        sonuc.append(satir)

    csv_yolu = yol("reports/aym_download_log.csv")
    with open(csv_yolu, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(sonuc[0].keys()))
        w.writeheader()
        w.writerows(sonuc)
    ok = sum(1 for s in sonuc if s["status"].startswith("ok"))
    log.info("AYM: %d/%d karar indirildi. Log: %s", ok, len(sonuc), csv_yolu)

# ---------------------------------------------------------------- HİGM
def higm(cfg, log, force=False):
    h = cfg["higm"]
    hedef = yol("data/raw/higm", dizin=True)
    sonuc = []
    oturum = requests.Session()
    oturum.headers["User-Agent"] = "bitirme-projesi-veri-toplama (akademik; iletisim: ogrenci)"
    for d in h["documents"]:
        dosya = hedef / f'{d["id"]}.pdf'
        satir = dict(
            access_date=BUGUN, doc_id=d["id"], title=d["title"], url=d["url"],
            status="", http_status="", bytes="", sha256="", path=str(dosya),
        )
        try:
            if dosya.exists() and not force:
                veri = dosya.read_bytes()
                satir.update(status="ok_cached", bytes=len(veri), sha256=sha256_bytes(veri))
            else:
                r = oturum.get(d["url"], timeout=60)
                satir["http_status"] = r.status_code
                if r.status_code != 200:
                    satir["status"] = f"http_{r.status_code}"
                elif r.content[:4] != b"%PDF":
                    satir["status"] = "invalid_content"
                else:
                    dosya.write_bytes(r.content)
                    satir.update(status="ok", bytes=len(r.content), sha256=sha256_bytes(r.content))
                time.sleep(2)
        except requests.RequestException as e:
            satir["status"] = f"error:{type(e).__name__}"
        log.info("%-40s %s", d["id"], satir["status"])
        sonuc.append(satir)

    csv_yolu = yol("reports/higm_download_log.csv")
    with open(csv_yolu, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(sonuc[0].keys()))
        w.writeheader()
        w.writerows(sonuc)
    ok = sum(1 for s in sonuc if s["status"].startswith("ok"))
    log.info("HİGM: %d/%d doküman indirildi. Log: %s", ok, len(sonuc), csv_yolu)

# ---------------------------------------------------------------- TBMM
def tbmm(cfg, log, force=False):
    """TBMM belgeleri için güvenilir bir otomatik indirme URL kalıbı yok (her biri elle,
    tarayıcıdan bulunup indirildi). Bu fonksiyon sadece dosyaların yerinde olduğunu
    doğrulayıp loglar -- indirme denemez."""
    t = cfg["tbmm"]
    hedef = yol("data/raw/tbmm", dizin=True)
    sonuc = []
    for d in t["documents"]:
        dosya = hedef / f'{d["id"]}.pdf'
        satir = dict(access_date=BUGUN, doc_id=d["id"], title=d["title"], status="", bytes="", sha256="", path=str(dosya))
        if dosya.exists():
            veri = dosya.read_bytes()
            satir.update(status="ok_manuel", bytes=len(veri), sha256=sha256_bytes(veri))
        else:
            satir["status"] = "missing_file"
        log.info("%-32s %s", d["id"], satir["status"])
        sonuc.append(satir)

    csv_yolu = yol("reports/tbmm_download_log.csv")
    with open(csv_yolu, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(sonuc[0].keys()))
        w.writeheader()
        w.writerows(sonuc)
    ok = sum(1 for s in sonuc if s["status"].startswith("ok"))
    log.info("TBMM: %d/%d belge yerinde. Log: %s", ok, len(sonuc), csv_yolu)
    eksik = [s for s in sonuc if s["status"] == "missing_file"]
    if eksik:
        log.warning("Eksik TBMM dosyaları (data/raw/tbmm/ klasörüne elle eklenmeli):")
        for s in eksik:
            log.warning("  %s", s["doc_id"])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("komut", choices=["mevzuat", "yargitay", "sources", "aym", "higm", "tbmm", "all"])
    ap.add_argument("--config")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--restart", action="store_true")
    a = ap.parse_args()
    cfg, log = load_config(a.config), get_logger("01_download")
    if a.komut in ("mevzuat", "all"):
        mevzuat(cfg, log, a.force)
    if a.komut in ("yargitay", "all"):
        yargitay(cfg, log, a.restart)
    if a.komut in ("sources", "all"):
        sources(cfg, log)
    if a.komut in ("aym", "all"):
        aym(cfg, log, a.force)
    if a.komut in ("higm", "all"):
        higm(cfg, log, a.force)
    if a.komut in ("tbmm", "all"):
        tbmm(cfg, log, a.force)

    


if __name__ == "__main__":
    main()
