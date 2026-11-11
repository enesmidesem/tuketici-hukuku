"""
09_chunk.py — token eşiğini aşan dokümanları türüne göre mantıksal sınırlardan böler.
Mevzuat/TBMM: MADDE sınırlarından.
AYM/HİGM/Yargıtay: Paragraf sınırlarından (\n\n).
Sadece eşiği aşan dokümanlara uygulanır; bölünen parçalar _chunk{N} eki alır.

Kullanım:
  python scripts/09_chunk.py --esik 28000
"""
import argparse
import json
import re

from transformers import AutoTokenizer

from common import get_logger, load_config, yol

TOKENIZER_ADI = "Qwen/Qwen2.5-7B-Instruct"
MADDE_RX = re.compile(r"(?=^MADDE \d+|^GEÇİCİ MADDE \d+|^EK MADDE \d+)", re.MULTILINE)
# AYM, HİGM ve Yargıtay kararları için çift satır sonu (paragraf) ayrımını yakalar
PARAGRAF_RX = re.compile(r"(?=\n\s*\n)")


def _parcalara_ayir(text: str, kaynak_turu: str) -> list[str]:
    if kaynak_turu in ("mevzuat", "tbmm"):
        parcalar = MADDE_RX.split(text)
    else:
        parcalar = PARAGRAF_RX.split(text)
    
    return [p for p in parcalar if p.strip()]


def _chunkla(text: str, tok, esik: int, kaynak_turu: str) -> list[str]:
    parcalar = _parcalara_ayir(text, kaynak_turu)
    
    # Mevzuat/TBMM dosyası olup MADDE içermiyorsa (örneğin tablo, ek liste),
    # güvenli liman olarak onu da paragraf bazlı bölmeyi deneriz.
    if len(parcalar) <= 1 and kaynak_turu in ("mevzuat", "tbmm"):
        parcalar = [p for p in PARAGRAF_RX.split(text) if p.strip()]

    if len(parcalar) <= 1:
        return [text]  # Hiçbir mantıksal sınır bulunamadıysa tek parça bırak

    chunklar, mevcut = [], ""
    for p in parcalar:
        aday = mevcut + p
        if mevcut and len(tok.encode(aday)) > esik:
            chunklar.append(mevcut)
            mevcut = p
        else:
            mevcut = aday
    if mevcut:
        chunklar.append(mevcut)
    return chunklar


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--esik", type=int, default=28000, help="chunk başına hedef token üst sınırı")
    a = ap.parse_args()
    
    cfg, log = load_config(), get_logger("09_chunk")
    log.info("Tokenizer yükleniyor: %s", TOKENIZER_ADI)
    tok = AutoTokenizer.from_pretrained(TOKENIZER_ADI)

    toplam_ozet = dict(bolunen_dokuman=0, eklenen_chunk=0)
    
    for ad in ("train", "validation", "test"):
        kaynak = yol(f"data/final/{ad}.jsonl")
        
        if not kaynak.exists():
            log.warning("%s bulunamadı, atlanıyor.", kaynak)
            continue
            
        kayitlar = [json.loads(s) for s in open(kaynak, encoding="utf-8")]
        once = len(kayitlar)
        yeni_kayitlar = []
        
        for k in kayitlar:
            n_token = len(tok.encode(k["text"]))
            if n_token <= a.esik:
                if "token_count" not in k:
                    k["token_count"] = n_token
                yeni_kayitlar.append(k)
                continue
                
            kaynak_turu = k.get("source", "bilinmeyen")
            parcalar = _chunkla(k["text"], tok, a.esik, kaynak_turu)
            
            log.info("%s (%s): %d token -> %d chunk'a bölündü", k["document_id"], kaynak_turu, n_token, len(parcalar))
            toplam_ozet["bolunen_dokuman"] += 1
            
            for i, parca in enumerate(parcalar, start=1):
                yeni_k = dict(k)
                yeni_k["document_id"] = f"{k['document_id']}_chunk{i}"
                yeni_k["text"] = parca
                yeni_k["char_count"] = len(parca)
                yeni_k["token_count"] = len(tok.encode(parca))
                yeni_kayitlar.append(yeni_k)

        with open(kaynak, "w", encoding="utf-8") as f:
            for k in yeni_kayitlar:
                f.write(json.dumps(k, ensure_ascii=False) + "\n")
                
        toplam_ozet[f"{ad}_once"] = once
        toplam_ozet[f"{ad}_sonra"] = len(yeni_kayitlar)
        toplam_ozet["eklenen_chunk"] += len(yeni_kayitlar) - once
        log.info("%s güncellendi: %d -> %d kayıt", ad.upper(), once, len(yeni_kayitlar))

    json.dump(toplam_ozet, open(yol("reports/chunk_summary.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()