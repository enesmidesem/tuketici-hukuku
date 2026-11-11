"""
10_statistics.py — pipeline'ın tüm aşamalarını özetleyen nihai istatistik tablosunu üretir.
Her aşamanın kendi script'inin yazdığı özet JSON/CSV dosyalarını okur; sabit (hardcoded)
sayı İÇERMEZ -- pipeline'ı tekrar çalıştırdığında bu tablo da otomatik güncellenir.

Kullanım:
  python scripts/10_statistics.py
"""
import json
import csv

from common import get_logger, load_config, yol


def _oku_json(path):
    p = yol(path)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def main():
    cfg, log = load_config(), get_logger("10_statistics")

    # JSON dosyalarını okuma
    y_stats = _oku_json(cfg.get("yargitay", {}).get("stats", "reports/yargitay_download_stats.json"))
    
    ext_mevzuat = _oku_json("reports/extract_summary_mevzuat.json")
    ext_tbmm = _oku_json("reports/extract_summary_tbmm.json")
    ext_aym = _oku_json("reports/extract_summary_aym.json")
    ext_higm = _oku_json("reports/extract_summary_higm.json")
    ext_yargitay = _oku_json("reports/extract_summary_yargitay.json")
    
    filt_mevzuat = _oku_json("reports/filter_summary_mevzuat.json")
    filt_tbmm = _oku_json("reports/filter_summary_tbmm.json")
    filt_aym = _oku_json("reports/filter_summary_aym.json")
    filt_higm = _oku_json("reports/filter_summary_higm.json")
    filt_yargitay = _oku_json("reports/filter_summary_yargitay.json")
    
    dedup = _oku_json("reports/dedup_summary.json")
    split = _oku_json("reports/split_summary.json")
    chunk = _oku_json("reports/chunk_summary.json")

    # Formatlama yardımcıları
    def ext_str(d): return f"{d.get('basarili', 0)}/{d.get('toplam', 0)}" if d else "0/0"
    def filt_str(d): return f"{d.get('tutulan', 0)}/{d.get('toplam', 0)}" if d else "0/0"

    # Split verilerini yeni formata (dict of dicts) göre okuma
    tr_m = split.get("mevzuat", {}).get("train", 0)
    tr_t = split.get("tbmm", {}).get("train", 0)
    tr_a = split.get("aym", {}).get("train", 0)
    tr_h = split.get("higm", {}).get("train", 0)
    tr_y = split.get("yargitay", {}).get("train", 0)
    
    vl_m = split.get("mevzuat", {}).get("validation", 0)
    vl_t = split.get("tbmm", {}).get("validation", 0)
    vl_a = split.get("aym", {}).get("validation", 0)
    vl_h = split.get("higm", {}).get("validation", 0)
    vl_y = split.get("yargitay", {}).get("validation", 0)
    
    ts_m = split.get("mevzuat", {}).get("test", 0)
    ts_t = split.get("tbmm", {}).get("test", 0)
    ts_a = split.get("aym", {}).get("test", 0)
    ts_h = split.get("higm", {}).get("test", 0)
    ts_y = split.get("yargitay", {}).get("test", 0)

    tr_toplam = tr_m + tr_t + tr_a + tr_h + tr_y
    vl_toplam = vl_m + vl_t + vl_a + vl_h + vl_y
    ts_toplam = ts_m + ts_t + ts_a + ts_h + ts_y

    asamalar = [
        ("Ham: Yargıtay taranan karar", y_stats.get("taranan", 0)),
        ("Ham: Yargıtay alan-filtresi sonrası tutulan", y_stats.get("tutulan", 0)),
        
        ("Extraction: Mevzuat başarılı/toplam", ext_str(ext_mevzuat)),
        ("Extraction: TBMM başarılı/toplam", ext_str(ext_tbmm)),
        ("Extraction: AYM başarılı/toplam", ext_str(ext_aym)),
        ("Extraction: HİGM başarılı/toplam", ext_str(ext_higm)),
        ("Extraction: Yargıtay ok", ext_yargitay.get("ok", 0)),
        
        ("Filtering: Mevzuat tutulan/toplam", filt_str(filt_mevzuat)),
        ("Filtering: TBMM tutulan/toplam", filt_str(filt_tbmm)),
        ("Filtering: AYM tutulan/toplam", filt_str(filt_aym)),
        ("Filtering: HİGM tutulan/toplam", filt_str(filt_higm)),
        ("Filtering: Yargıtay tutulan", filt_yargitay.get("tutuldu", 0)),
        
        ("Dedup: başlangıç", dedup.get("baslangic", 0)),
        ("Dedup: tam kopya elenen", dedup.get("tam_kopya", 0)),
        ("Dedup: yakın kopya elenen", dedup.get("yakin_kopya", 0)),
        ("Dedup: final", dedup.get("final", 0)),
        
        ("Split: train (Mevz/TBMM/AYM/HIGM/Yarg)", f"{tr_toplam} ({tr_m}/{tr_t}/{tr_a}/{tr_h}/{tr_y})"),
        ("Split: validation (Mevz/TBMM/AYM/HIGM/Yarg)", f"{vl_toplam} ({vl_m}/{vl_t}/{vl_a}/{vl_h}/{vl_y})"),
        ("Split: test (Mevz/TBMM/AYM/HIGM/Yarg)", f"{ts_toplam} ({ts_m}/{ts_t}/{ts_a}/{ts_h}/{ts_y})"),
        
        ("Chunk: bölünen doküman sayısı", chunk.get("bolunen_dokuman", 0)),
        ("Final: train", chunk.get("train_sonra", tr_toplam)),
        ("Final: validation", chunk.get("validation_sonra", vl_toplam)),
        ("Final: test", chunk.get("test_sonra", ts_toplam)),
        
        ("Final: toplam", (chunk.get("train_sonra") or tr_toplam) + 
                          (chunk.get("validation_sonra") or vl_toplam) + 
                          (chunk.get("test_sonra") or ts_toplam)),
    ]

    log.info("=" * 80)
    log.info("VERİ SETİ ÖZET TABLOSU")
    log.info("=" * 80)
    for ad, deger in asamalar:
        log.info("%-55s %s", ad, str(deger))
    log.info("=" * 80)

    csv_yolu = yol("reports/pipeline_ozet.csv")
    with open(csv_yolu, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["asama", "deger"])
        w.writerows(asamalar)
    log.info("Kaydedildi: %s", csv_yolu)


if __name__ == "__main__":
    main()