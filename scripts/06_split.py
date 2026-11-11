"""
06_split.py — Tüm veri setlerini (Mevzuat, TBMM, AYM, HİGM, Yargıtay) train/validation/test
olarak doküman düzeyinde ayırır ve TXT formatındaki verileri metadata içeren JSONL formatına çevirir.

Rehber: %90 train, %5 validation, %5 test, sabit seed. Her veri kümesi ayrı ayrı split
edilip sonradan birleştirilir (böylece az sayıdaki AYM, TBMM gibi belgelerin test/val 
kümelerinde hiç temsil edilmeme riski önlenir).

Çok büyük dokümanlar (varsayılan: 300.000 karakterden uzun, yaklaşık 100.000+ token) HER ZAMAN
train'e gider; böylece tek bir doküman validation/test setinin büyük kısmını oluşturamaz
(ör. tbmm_kanun_6502_orijinal ~243k token = validation'ın %44'ü idi). Kapatmak için --buyuk-karakter 0.

Kullanım:
  python scripts/06_split.py --train-oran 0.9 --val-oran 0.05 --seed 42
"""
import argparse
import json
import random

from common import get_logger, load_config, yol


def _split_3(kayitlar, train_oran, val_oran, seed, buyuk_karakter=0):
    """Dönüş: (train, val, test, zorunlu_train_buyukler)."""
    # DÜZELTME: çok büyük dokümanlar önce ayrılır ve doğrudan train'e eklenir.
    buyukler, kalan = [], []
    for k in kayitlar:
        boy = k.get("char_count") or len(k.get("text", ""))
        (buyukler if buyuk_karakter and boy > buyuk_karakter else kalan).append(k)
    tr, vl, ts = _split_3_cekirdek(kalan, train_oran, val_oran, seed)
    return buyukler + tr, vl, ts, buyukler


def _split_3_cekirdek(kayitlar, train_oran, val_oran, seed):
    rastgele = random.Random(seed)
    kopya = kayitlar[:]
    rastgele.shuffle(kopya)
    n = len(kopya)
    
    # 3 belgeden azsa bölemeyiz, hepsini train yap
    if n < 3:
        return kopya, [], []
        
    # Her kümeye en az 1 belge düşmesini garanti altına alıyoruz
    val_adet = max(1, int(n * val_oran))
    test_adet = max(1, int(n * (1.0 - train_oran - val_oran)))
    train_adet = n - val_adet - test_adet
    
    return kopya[:train_adet], kopya[train_adet:train_adet+val_adet], kopya[train_adet+val_adet:]


def _txt_klasorunu_jsonl_yapisiyla_oku(klasor_adi):
    """Belirtilen txt klasöründeki verileri okur ve Vize Rehberi standardında dict olarak döner."""
    dizin = yol(f"data/final/{klasor_adi}")
    kayitlar = []
    
    if not dizin.exists():
        return kayitlar
        
    for txt_yolu in sorted(dizin.glob("*.txt")):
        metin = txt_yolu.read_text(encoding="utf-8")
        kayitlar.append(dict(
            document_id=f"{klasor_adi}:{txt_yolu.stem}",
            source=klasor_adi,
            document_type=klasor_adi,
            language="tr",
            char_count=len(metin),
            text=metin
        ))
    return kayitlar


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--train-oran", type=float, default=0.9)
    ap.add_argument("--val-oran", type=float, default=0.05)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--buyuk-karakter", type=int, default=300000,
                    help="Bu karakter sayısından uzun dokümanlar zorunlu train'e gider (0 = kapalı)")
    ap.add_argument("--config")
    a = ap.parse_args()
    
    cfg, log = load_config(a.config), get_logger("06_split")

    tum_train, tum_val, tum_test = [], [], []
    ozet_dict = {}

    # 1. TXT Tabanlı Klasörlerin İşlenmesi (Mevzuat, TBMM, AYM, HİGM)
    txt_kaynaklar = ["mevzuat", "tbmm", "aym", "higm"]
    for kaynak in txt_kaynaklar:
        kayitlar = _txt_klasorunu_jsonl_yapisiyla_oku(kaynak)
        if not kayitlar:
            continue
            
        tr, vl, ts, buyuk = _split_3(kayitlar, a.train_oran, a.val_oran, a.seed, a.buyuk_karakter)
        for b in buyuk:
            log.info("   %s çok büyük (%d karakter > %d): zorunlu train",
                     b["document_id"], b["char_count"], a.buyuk_karakter)
        tum_train.extend(tr)
        tum_val.extend(vl)
        tum_test.extend(ts)
        
        ozet_dict[kaynak] = {"toplam": len(kayitlar), "train": len(tr), "validation": len(vl), "test": len(ts),
                             "zorunlu_train_buyuk": [b["document_id"] for b in buyuk]}
        log.info("%-10s: %5d kayıt -> Train: %4d, Val: %4d, Test: %4d", 
                 kaynak.upper(), len(kayitlar), len(tr), len(vl), len(ts))

    # 2. Yargıtay Verisinin (JSONL) İşlenmesi
    yarg_yolu = yol("data/final/yargitay_deduped.jsonl")
    if yarg_yolu.exists():
        yarg_kayitlar = [json.loads(s) for s in open(yarg_yolu, encoding="utf-8")]
        
        for y in yarg_kayitlar:
            if "language" not in y: y["language"] = "tr"
            if "char_count" not in y: y["char_count"] = len(y.get("text", ""))
            
        y_tr, y_vl, y_ts, y_buyuk = _split_3(yarg_kayitlar, a.train_oran, a.val_oran, a.seed, a.buyuk_karakter)
        tum_train.extend(y_tr)
        tum_val.extend(y_vl)
        tum_test.extend(y_ts)
        
        ozet_dict["yargitay"] = {"toplam": len(yarg_kayitlar), "train": len(y_tr), "validation": len(y_vl), "test": len(y_ts),
                                 "zorunlu_train_buyuk": [b["document_id"] for b in y_buyuk]}
        log.info("%-10s: %5d kayıt -> Train: %4d, Val: %4d, Test: %4d", 
                 "YARGITAY", len(yarg_kayitlar), len(y_tr), len(y_vl), len(y_ts))

    # 3. Kümelerin Karıştırılması (Shuffle)
    random.Random(a.seed).shuffle(tum_train)
    random.Random(a.seed + 1).shuffle(tum_val)
    random.Random(a.seed + 2).shuffle(tum_test)

    # 4. JSONL Olarak Diske Yazma
    datasets = (("train", tum_train), ("validation", tum_val), ("test", tum_test))
    for ad, veri in datasets:
        hedef = yol(f"data/final/{ad}.jsonl")
        with open(hedef, "w", encoding="utf-8") as f:
            for v in veri:
                f.write(json.dumps(v, ensure_ascii=False) + "\n")
        log.info("%s_SETI: Toplam %d belge oluşturuldu -> %s", ad.upper(), len(veri), hedef)

    json.dump(ozet_dict, open(yol("reports/split_summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()