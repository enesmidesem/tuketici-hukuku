"""
04_filter.py — temizlenmiş veriye açık filtreler uygular, data/filtered altına yazar.
Rehberin 8. bölümündeki filtreleme adımı: too_short, wrong_language, out_of_domain.

Not: too_short kontrolü aslında 02_extract.py ve 03_clean.py içinde zaten inline
yapılıyordu (örn. 200 karakterden kısa Yargıtay gövdeleri elleniyordu). Bu script o
kontrolleri BURADA DA tekrarlayıp tek, merkezi ve raporlanabilir bir filtreleme
adımı olarak belgeliyor -- rehberin istediği "her aşama ayrı script" ilkesine uysun diye.

out_of_domain (yalnızca Yargıtay): 01_download.py'deki regex taraması "6502/4077" geçen
her kararı almıştı, ama bu tarama "2015/6502" gibi esas/soruşturma numaralarını ve
tüketici hukuku dışı ceza kararlarını da getirdi. Bu yüzden burada iki ek kural var:
  - ceza_dairesi    : mahkeme adında "Ceza" geçen kararlar elenir (tüketici hukuku
                      hukuk dairelerinde görülür).
  - kanun_atfi_yok  : 6502/4077 yalnızca "X sayılı ..." atfı olarak geçmiyorsa elenir.

Mevzuat, TBMM, AYM ve HİGM elle/özel seçilmiş dokümanlardan oluştuğu için onlarda 
ceza/kanun_atfı (out_of_domain) filtresi kullanılmamaktadır.

Kullanım:
  python scripts/04_filter.py mevzuat
  python scripts/04_filter.py yargitay
  python scripts/04_filter.py tbmm
  python scripts/04_filter.py aym
  python scripts/04_filter.py higm
  python scripts/04_filter.py all
"""
import argparse
import csv
import json
import re
import shutil
from collections import Counter

from common import get_logger, load_config, yol

MIN_KARAKTER = 200
# Türkçe'ye özgü karakterler; bir metinde bunlardan hiç yoksa dil şüphesi doğar
TURKCE_KARAKTER_RX = re.compile(r"[çÇğĞıİöÖşŞüÜ]")

# 6502/4077 yalnızca "X sayılı ..." atfı olarak sayılır; "2015/6502" gibi esas/soruşturma
# numaraları ve "6.502" gibi sayılar eşleşmez.
KANUN_ATFI_RX = re.compile(
    r"(?<![\d/])(?:6502|4077)(?![.,]\d)\s*(?:say[ıi]l\w*|s\s*\.|tüketici|\.{2,}|numaralı|no\b)",
    re.IGNORECASE,
)


def _dil_supheli_mi(text: str) -> bool:
    if len(text) < 500:
        return False  # çok kısa metinlerde dil tahmini güvenilmez, atla
    return not TURKCE_KARAKTER_RX.search(text[:2000])


def _genel_txt_klasor_filtrele(klasor_adi, cfg, log):
    """Mevzuat, TBMM, AYM ve HİGM klasörleri için genel txt filtreleme mantığı."""
    kaynak = yol(f"data/cleaned/{klasor_adi}", dizin=True)
    hedef = yol(f"data/filtered/{klasor_adi}", dizin=True)
    
    if not kaynak.exists():
        log.warning(f"{klasor_adi} kaynak klasörü bulunamadı: {kaynak}")
        return

    sonuc = []
    for txt_yolu in sorted(kaynak.glob("*.txt")):
        doc_id = txt_yolu.stem
        metin = txt_yolu.read_text(encoding="utf-8")
        
        if len(metin) < MIN_KARAKTER:
            sonuc.append(dict(doc_id=doc_id, karar="elendi", neden="too_short"))
            continue
        if _dil_supheli_mi(metin):
            sonuc.append(dict(doc_id=doc_id, karar="elendi", neden="wrong_language"))
            continue
            
        shutil.copy(txt_yolu, hedef / txt_yolu.name)
        sonuc.append(dict(doc_id=doc_id, karar="tutuldu", neden=""))

    csv_yolu = yol(f"reports/{klasor_adi}_filter_log.csv")
    if sonuc:
        with open(csv_yolu, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["doc_id", "karar", "neden"])
            w.writeheader()
            w.writerows(sonuc)
            
    tutulan = sum(1 for s in sonuc if s["karar"] == "tutuldu")
    log.info(f"{klasor_adi.upper()} filtreleme: {tutulan}/{len(sonuc)} tutuldu. Log: {csv_yolu}")

    json.dump(dict(toplam=len(sonuc), tutulan=tutulan),
              open(yol(f"reports/filter_summary_{klasor_adi}.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)


def filtrele_yargitay(cfg, log):
    kaynak = yol("data/cleaned/yargitay_cleaned.jsonl")
    hedef = yol("data/filtered/yargitay_filtered.jsonl")
    elenen_yolu = yol("reports/yargitay_filter_elenenler.csv")
    sayac = Counter()
    
    if not kaynak.exists():
        log.warning(f"Yargıtay kaynak dosyası bulunamadı: {kaynak}")
        return
        
    with open(kaynak, encoding="utf-8") as fin, \
         open(hedef, "w", encoding="utf-8") as fout, \
         open(elenen_yolu, "w", newline="", encoding="utf-8") as flog:
        w = csv.writer(flog)
        w.writerow(["document_id", "court", "neden"])
        for satir in fin:
            row = json.loads(satir)
            metin = row["text"]
            neden = None
            if len(metin) < MIN_KARAKTER:
                neden = "too_short"
            elif _dil_supheli_mi(metin):
                neden = "wrong_language"
            elif "Ceza" in (row.get("court") or ""):
                neden = "ceza_dairesi"          # alan dışı: tüketici hukuku hukuk dairelerinde
            elif not KANUN_ATFI_RX.search(metin):
                neden = "kanun_atfi_yok"        # 6502/4077 yalnızca numara olarak geçiyor
                
            if neden:
                sayac[neden] += 1
                w.writerow([row.get("document_id", ""), row.get("court"), neden])
                continue
                
            fout.write(json.dumps(row, ensure_ascii=False) + "\n")
            sayac["tutuldu"] += 1

    log.info("Yargıtay filtreleme: %s -> %s", dict(sayac), hedef)
    json.dump(dict(sayac), open(yol("reports/filter_summary_yargitay.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("komut", choices=["mevzuat", "yargitay", "tbmm", "aym", "higm", "all"])
    ap.add_argument("--config")
    a = ap.parse_args()
    
    cfg, log = load_config(a.config), get_logger("04_filter")
    
    if a.komut in ("mevzuat", "all"):
        _genel_txt_klasor_filtrele("mevzuat", cfg, log)
    if a.komut in ("tbmm", "all"):
        _genel_txt_klasor_filtrele("tbmm", cfg, log)
    if a.komut in ("aym", "all"):
        _genel_txt_klasor_filtrele("aym", cfg, log)
    if a.komut in ("higm", "all"):
        _genel_txt_klasor_filtrele("higm", cfg, log)
    if a.komut in ("yargitay", "all"):
        filtrele_yargitay(cfg, log)


if __name__ == "__main__":
    main()