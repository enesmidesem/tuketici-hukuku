"""
08_token_report.py — her dokümanın token sayısını tek tek listeler, eşiği aşanları işaretler.
Chunk'lama kararı vermeden önce hangi dokümanların sorunlu olduğunu netleştirir.

Kullanım:
  python scripts/08_token_report.py --esik 32768
"""
import argparse
import csv
import json

from transformers import AutoTokenizer

from common import get_logger, load_config, yol

TOKENIZER_ADI = "Qwen/Qwen2.5-7B-Instruct"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--esik", type=int, default=32768, help="context window sınırı")
    a = ap.parse_args()
    
    cfg, log = load_config(), get_logger("08_token_report")
    log.info("Tokenizer yükleniyor: %s", TOKENIZER_ADI)
    tok = AutoTokenizer.from_pretrained(TOKENIZER_ADI)

    satirlar = []
    # 'val' yerine vize rehberi standardı olan 'validation' kullanılarak güncellendi
    for ad in ("train", "validation", "test"):
        kaynak = yol(f"data/final/{ad}.jsonl")
        
        if not kaynak.exists():
            log.warning("%s bulunamadı, atlanıyor.", kaynak)
            continue
            
        for satir in open(kaynak, encoding="utf-8"):
            row = json.loads(satir)
            n_token = len(tok.encode(row["text"]))
            satirlar.append(dict(
                set=ad, document_id=row["document_id"], n_token=n_token,
                esik_asildi=n_token > a.esik,
            ))

    asanlar = [s for s in satirlar if s["esik_asildi"]]
    log.info("%d/%d doküman %d token eşiğini aşıyor:", len(asanlar), len(satirlar), a.esik)
    
    for s in sorted(asanlar, key=lambda x: -x["n_token"]):
        log.info("  %s (%s) -> %d token", s["document_id"], s["set"], s["n_token"])

    csv_yolu = yol("reports/token_per_doc.csv")
    with open(csv_yolu, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["set", "document_id", "n_token", "esik_asildi"])
        w.writeheader()
        w.writerows(satirlar)
        
    log.info("Tüm dokümanların token raporu kaydedildi: %s", csv_yolu)


if __name__ == "__main__":
    main()