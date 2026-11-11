"""
07_token_count.py — train, validation ve test setlerinin kelime, token sayısı
ve DOKÜMAN BAŞINA token dağılımını (min/medyan/ortalama/p95/maks) hesaplar.
Dağılım istatistikleri chunk boyutu kararı için gereklidir (rehber 10. bölüm).
Tokenizer: Qwen2.5 (sadece tokenizer indirilir, model ağırlıkları değil).

Kullanım:
  python scripts/07_token_count.py
"""
import json
import statistics
from collections import defaultdict

from transformers import AutoTokenizer

from common import get_logger, load_config, yol

TOKENIZER_ADI = "Qwen/Qwen2.5-7B-Instruct"


def _yuzdelik(siralanan, p):
    if not siralanan:
        return 0
    k = (len(siralanan) - 1) * p
    alt, ust = int(k), min(int(k) + 1, len(siralanan) - 1)
    if alt == ust:
        return siralanan[alt]
    return siralanan[alt] + (siralanan[ust] - siralanan[alt]) * (k - alt)


def _dagilim(token_sayilari):
    if not token_sayilari:
        return dict(min=0, medyan=0, ortalama=0, p95=0, maks=0)
    s = sorted(token_sayilari)
    return dict(
        min=s[0], medyan=round(statistics.median(s)),
        ortalama=round(sum(s) / len(s)), p95=round(_yuzdelik(s, 0.95)), maks=s[-1],
    )


def main():
    cfg, log = load_config(), get_logger("07_token_count")
    log.info("Tokenizer indiriliyor: %s (ilk çalıştırmada biraz sürebilir)", TOKENIZER_ADI)
    
    # Sadece tokenizer indirilir, bu işlem bellek (RAM) yormaz
    tok = AutoTokenizer.from_pretrained(TOKENIZER_ADI)

    ozet, dagilim_kayitlari = {}, []
    
    # "val" yerine vize rehberi standardı olan "validation" ve yeni eklenen "test" setleri taramaya dahil edildi
    for ad in ("train", "validation", "test"):
        kaynak = yol(f"data/final/{ad}.jsonl")
        
        if not kaynak.exists():
            log.warning("%s bulunamadı, atlanıyor.", kaynak)
            continue
            
        kelime_toplam, token_toplam, kayit_sayisi = 0, 0, 0
        token_sayilari = defaultdict(list)
        
        for satir in open(kaynak, encoding="utf-8"):
            row = json.loads(satir)
            metin = row["text"]
            
            # 06_split adımında metadata içine eklediğimiz "source" değerini kullanarak dinamik sınıflandırma
            tur = row.get("source", "bilinmeyen")
            
            n_token = len(tok.encode(metin))
            kelime_toplam += len(metin.split())
            token_toplam += n_token
            kayit_sayisi += 1
            
            token_sayilari[tur].append(n_token)
            token_sayilari["tumu"].append(n_token)
            
        ozet[ad] = dict(kayit=kayit_sayisi, kelime=kelime_toplam, token=token_toplam)
        log.info("%s: %d kayıt, %s kelime, %s token",
                  ad.upper(), kayit_sayisi, f"{kelime_toplam:,}", f"{token_toplam:,}")

        for tur, sayilar in token_sayilari.items():
            d = _dagilim(sayilar)
            log.info("  [%s / %s] n=%d  min=%d  medyan=%d  ortalama=%d  p95=%d  maks=%d",
                      ad, tur, len(sayilar), d["min"], d["medyan"], d["ortalama"], d["p95"], d["maks"])
            dagilim_kayitlari.append(dict(set=ad, tur=tur, n=len(sayilar), **d))

    toplam_token = sum(o["token"] for o in ozet.values())
    toplam_kelime = sum(o["kelime"] for o in ozet.values())
    log.info("TOPLAM: %s kelime, %s token (kelime başına ortalama %.2f token)",
              f"{toplam_kelime:,}", f"{toplam_token:,}", toplam_token / max(toplam_kelime, 1))

    import csv
    csv_yolu = yol("reports/token_count.csv")
    with open(csv_yolu, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["set", "kayit", "kelime", "token"])
        w.writeheader()
        for ad, o in ozet.items():
            w.writerow(dict(set=ad, **o))

    dagilim_csv = yol("reports/token_dagilim.csv")
    with open(dagilim_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["set", "tur", "n", "min", "medyan", "ortalama", "p95", "maks"])
        w.writeheader()
        w.writerows(dagilim_kayitlari)

    log.info("Kaydedildi: %s, %s", csv_yolu, dagilim_csv)


if __name__ == "__main__":
    main()