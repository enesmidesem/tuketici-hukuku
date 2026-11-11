"""
05_deduplicate.py — Yargıtay kararlarında tam kopya ve yakın kopya tespiti/eleme.
Mevzuat, TBMM, AYM ve HİGM dokümanlarına deduplication uygulanmaz (ayrı ve özgün metinler).
Bu belgeler doğrudan data/final/ altındaki ilgili klasörlere taşınır.

Yöntem:
  1) Tam kopya: normalize edilmiş metnin SHA-256 hash'i aynıysa -> kopya, ilkini tut.
  2) Yakın kopya: MinHash (5-kelimelik shingle, 128 permütasyon) + LSH ile ADAY bulunur,
     her aday için GERÇEK Jaccard hesaplanır ve yalnızca Jaccard >= eşik olan karar elenir.
     Kararlar uzundan kısaya işlenir: bir karar, zaten tutulmuş (daha uzun veya eşit) bir
     karara Jaccard >= eşik benziyorsa elenir; aksi halde tutulur. Böylece elenen her
     karar, tutulan bir kararla doğrudan ve doğrulanmış olarak benzerdir.

Neden değişti (Kasım 2026): önceki sürüm LSH'nin döndürdüğü adayları doğrulamadan, "yıldız
kümeleme" ile eliyordu (bir kararın tüm komşuları tek kümeye girer, en uzun olan temsilci olur).
Üyeler temsilciyle değil, kümenin ilk kararıyla benzer olduğu için 292 elenen çiftin 85'inin
(%29) gerçek Jaccard'ı 0.80'in altındaydı (en düşüğü 0.40) ve elle incelemede bu çiftler
farklı kararlar çıktı (reports/dedup_inceleme.csv).

Eşik: varsayılan 0.83. Elle incelenen 30 çiftte farklı karar çiftleri en fazla 0.823,
gerçekten aynı karar çiftleri en az 0.834 çıktı; eşik bu ikisinin arasına konuldu.
(Rehberin örnek eşiği 0.85'tir. Örnek küçük olduğundan eşik, yeniden çalıştırma sonrası
scripts/22_dedup_inceleme.py ile bir kez daha doğrulanmalıdır.)

Seed: MinHash datasketch'in varsayılan seed=1 değeriyle çalışır, kodda rastgelelik yoktur;
işlem sırası (uzunluk azalan, eşitlikte document_id) sabit olduğundan sonuç deterministiktir.

Kullanım:
  python scripts/05_deduplicate.py
Seçenekler: --jaccard-esik 0.83  (varsayılan)   --aday-esik  (varsayılan: eşik - 0.1)
"""
import argparse
import csv
import hashlib
import json
import re
import shutil

from datasketch import MinHash, MinHashLSH

from common import get_logger, load_config, yol

VARSAYILAN_ESIK = 0.83


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def _shingle_seti(text: str, k: int = 5) -> set:
    kelimeler = text.split()
    return {" ".join(kelimeler[i:i + k]) for i in range(max(0, len(kelimeler) - k + 1))}


def _minhash(shingles: set, num_perm: int = 128) -> MinHash:
    m = MinHash(num_perm=num_perm)
    for s in shingles:
        m.update(s.encode("utf-8"))
    return m


def _jaccard(a: set, b: set) -> float:
    return len(a & b) / max(len(a | b), 1)


def yakin_kopya_ele(kayitlar, esik, aday_esik=None, num_perm=128, onbellek=None):
    """Doğrulamalı yakın kopya eleme.

    kayitlar : [{"document_id":..., "text":...}, ...] (tam kopyaları ayıklanmış)
    esik     : bir karar, tutulmuş bir karara Jaccard >= esik benziyorsa elenir
    aday_esik: LSH aday eşiği (varsayılan esik-0.1: aday kaçırma ihtimalini azaltır;
               kesin karar her zaman gerçek Jaccard ile verilir)
    onbellek : isteğe bağlı dict; farklı eşiklerle tekrar çağrılırken shingle/MinHash'i yeniden
               hesaplamamak için (scripts/22_dedup_inceleme.py kullanır)

    Dönüş: (nihai, elenenler)  nihai = girdi sırası korunmuş tutulan kararlar,
           elenenler = [{"document_id", "temsilci", "jaccard"}, ...]
    """
    if aday_esik is None:
        aday_esik = max(0.5, esik - 0.1)
    id_to_kayit = {k["document_id"]: k for k in kayitlar}

    def ozellik(did):
        if onbellek is not None and did in onbellek:
            return onbellek[did]
        sh = _shingle_seti(_normalize(id_to_kayit[did]["text"]))
        mh = _minhash(sh, num_perm) if sh else None
        if onbellek is not None:
            onbellek[did] = (sh, mh)
        return sh, mh

    sirali = sorted(kayitlar, key=lambda k: (-len(k["text"]), k["document_id"]))
    lsh = MinHashLSH(threshold=aday_esik, num_perm=num_perm)
    tutulan, elenenler = set(), []
    for k in sirali:
        did = k["document_id"]
        sh, mh = ozellik(did)
        if not sh:  # shingle üretilemeyen (çok kısa) metin: elenmez
            tutulan.add(did)
            continue
        en_iyi, en_iyi_j = None, 0.0
        for cid in lsh.query(mh):
            j = _jaccard(sh, ozellik(cid)[0])
            if j > en_iyi_j or (j == en_iyi_j and en_iyi is not None and cid < en_iyi):
                en_iyi, en_iyi_j = cid, j
        if en_iyi is not None and en_iyi_j >= esik:
            elenenler.append(dict(document_id=did, temsilci=en_iyi, jaccard=round(en_iyi_j, 4)))
        else:
            lsh.insert(did, mh)
            tutulan.add(did)
    nihai = [k for k in kayitlar if k["document_id"] in tutulan]
    return nihai, elenenler


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jaccard-esik", type=float, default=VARSAYILAN_ESIK)
    ap.add_argument("--aday-esik", type=float, default=None)
    ap.add_argument("--config")
    a = ap.parse_args()
    cfg, log = load_config(a.config), get_logger("05_deduplicate")

    kaynak = yol("data/filtered/yargitay_filtered.jsonl")
    if not kaynak.exists():
        log.warning("Yargıtay filtrelenmiş dosyası bulunamadı: %s", kaynak)
        return

    kayitlar = [json.loads(s) for s in open(kaynak, encoding="utf-8")]
    log.info("Başlangıç: %d karar", len(kayitlar))

    # --- 1) Tam kopya eleme (ilk görülen tutulur) ---
    gorulen_hash = {}
    tam_kopya_elenen = []
    benzersiz = []
    for k in kayitlar:
        h = hashlib.sha256(_normalize(k["text"]).encode("utf-8")).hexdigest()
        if h in gorulen_hash:
            tam_kopya_elenen.append(dict(document_id=k["document_id"], tekrar_eden=gorulen_hash[h]))
        else:
            gorulen_hash[h] = k["document_id"]
            benzersiz.append(k)
    log.info("Tam kopya eleme: %d karar silindi, %d kaldı", len(tam_kopya_elenen), len(benzersiz))

    # --- 2) Yakın kopya eleme (MinHash + LSH aday, gerçek Jaccard doğrulama) ---
    nihai, yakin_kopya_elenen = yakin_kopya_ele(benzersiz, a.jaccard_esik, a.aday_esik)
    en_dusuk = min((e["jaccard"] for e in yakin_kopya_elenen), default=None)
    log.info("Yakın kopya eleme: %d karar silindi, %d kaldı (eşik %.2f, elenen çiftlerin en düşük Jaccard'ı: %s)",
             len(yakin_kopya_elenen), len(nihai), a.jaccard_esik, en_dusuk)

    hedef = yol("data/final/yargitay_deduped.jsonl")
    hedef.parent.mkdir(parents=True, exist_ok=True)
    with open(hedef, "w", encoding="utf-8") as f:
        for k in nihai:
            f.write(json.dumps(k, ensure_ascii=False) + "\n")

    log_yolu = yol("reports/yargitay_dedup_log.csv")
    log_yolu.parent.mkdir(parents=True, exist_ok=True)
    with open(log_yolu, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["tur", "document_id", "eslesen", "jaccard"])
        w.writeheader()
        for e in tam_kopya_elenen:
            w.writerow(dict(tur="tam_kopya", document_id=e["document_id"], eslesen=e["tekrar_eden"], jaccard=1.0))
        for e in yakin_kopya_elenen:
            w.writerow(dict(tur="yakin_kopya", document_id=e["document_id"], eslesen=e["temsilci"], jaccard=e["jaccard"]))

    log.info("Özet: %d -> %d karar (%d tam kopya + %d yakın kopya elendi). Çıktı: %s, log: %s",
             len(kayitlar), len(nihai), len(tam_kopya_elenen), len(yakin_kopya_elenen), hedef, log_yolu)

    ozet = dict(baslangic=len(kayitlar), tam_kopya=len(tam_kopya_elenen),
                yakin_kopya=len(yakin_kopya_elenen), final=len(nihai),
                jaccard_esik=a.jaccard_esik,
                aday_esik=a.aday_esik if a.aday_esik is not None else max(0.5, a.jaccard_esik - 0.1),
                yontem="MinHash(5-kelime shingle, 128 perm, seed=1) + LSH aday + gercek Jaccard dogrulama, uzundan kisaya")
    json.dump(ozet, open(yol("reports/dedup_summary.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)

    # --- 3) Diğer Veri Setlerini (Mevzuat, TBMM, AYM, HİGM) Final Klasörüne Taşıma ---
    ek_klasorler = ["mevzuat", "tbmm", "aym", "higm"]
    for klasor in ek_klasorler:
        k_kaynak = yol(f"data/filtered/{klasor}")
        k_hedef = yol(f"data/final/{klasor}")
        if k_kaynak.exists():
            if k_hedef.exists():
                shutil.rmtree(k_hedef)
            shutil.copytree(k_kaynak, k_hedef)
            log.info(f"{klasor.upper()} dosyaları data/final/{klasor} altına kopyalandı.")


if __name__ == "__main__":
    main()