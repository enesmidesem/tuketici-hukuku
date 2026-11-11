#!/usr/bin/env python
"""17_enrich_metadata.py - corpus kayıtlarına rehberin istediği metadata'yı ekler
ve dil / alt konu dağılım raporlarını üretir.

Eklenen / hesaplanan alanlar
  Türetilen (her çalıştırmada yeniden hesaplanır):
    char_count, token_count, language_detected, subtopic
  Tamamlayıcı (yalnızca ALAN BOŞSA doldurulur, var olan değere dokunulmaz;
    kaynak: reports/pdf_manifest.csv ve *_download_log.csv, yoksa config.yaml):
    title, url, publication_year
  Bilgi bulunamazsa alan None bırakılır; hiçbir değer uydurulmaz.

Varsayılan mod DRY-RUN'dır: hiçbir final dosyası değişmez, sadece raporlar yazılır.
--apply verilirse önce data/final/_backup_before_enrich/ altına yedek alınır
(yedek zaten varsa üzerine yazılmaz), sonra dosyalar güncellenir.

Alt konu (subtopic) anahtar-kelime yoğunluğuna dayalı bir HEURİSTİKTİR; kesin etiket
değildir. Doğruluğunu ölçmek için reports/subtopic_kontrol.csv (her konudan en az 5 + rastgele,
toplam 60 örnek) üretilir; "dogru_mu" sütununu elle doldurup oranı Dataset Card'a yazın.

Kullanım:
  python scripts/17_enrich_metadata.py --no-tokens            # hızlı deneme
  python scripts/17_enrich_metadata.py --tokenizer Qwen/Qwen3-4B-Base
  python scripts/17_enrich_metadata.py --tokenizer Qwen/Qwen3-4B-Base --apply
"""
import argparse
import csv
import json
import random
import re
import shutil
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import load_config  # noqa: E402

try:
    from langdetect import DetectorFactory, detect
    DetectorFactory.seed = 0
except ImportError:  # pragma: no cover
    detect = None

SPLITS = ["train", "validation", "test"]

# ------------------------------------------------------------------ alt konu taksonomisi
# (ağırlık, anahtar kelimeler) - küçük harf, Türkçe. "ayıp" kökü ayıplı/ayıpların vb. yakalar.
SUBTOPICS = {
    "ayipli_mal_hizmet": (1.0, ["ayıp", "ayıb", "misli ile değişim", "ücretsiz onarım", "seçimlik hak",
                                "sözleşmeden dönme", "bedel iadesi", "bedelden indirim"]),
    "mesafeli_kapida_satis": (1.0, ["mesafeli", "cayma hakkı", "cayma süresi", "elektronik ticaret",
                                    "ön bilgilendirme", "kapıdan satış", "iş yeri dışında",
                                    "internet üzerinden", "teslim alma"]),
    "garanti_satis_sonrasi": (1.0, ["garanti belgesi", "garanti süresi", "satış sonrası hizmet",
                                    "yetkili servis", "kullanım ömrü", "tamir süresi",
                                    "yedek parça", "onarım süresi", "servis istasyonu"]),
    "finansal_kredi": (1.0, ["tüketici kredisi", "kredi kartı", "konut finansmanı", "kredi sözleşmesi",
                             "taksit", "finansal", "dosya masrafı", "hesap işletim"]),
    "haksiz_sart_sozlesme": (1.0, ["haksız şart", "genel işlem şart", "sözleşme şartı",
                                   "abonelik sözleşmesi", "ön ödemeli"]),
    "reklam_ticari_uygulama": (1.0, ["reklam", "haksız ticari uygulama", "aldatıcı", "fiyat etiketi",
                                     "indirimli satış", "fiyat indirim", "etkileyici", "kampanya", "ticari uygulama"]),
    "konut_paket_tur_devre": (1.0, ["konut satış", "devre mülk", "devre tatil", "paket tur",
                                    "ön ödemeli konut", "bina tamamlama", "bağımsız bölüm", "arsa payı"]),
    "uyusmazlik_yaptirim": (0.5, ["tüketici hakem heyeti", "idari para cezası", "uzlaşma",
                                  "arabuluculuk", "tüketici konseyi"]),
}
# NOT: "faiz", "tatil" (adli tatil), "başvuru" (temyiz başvurusu), "uyuşmazlık" ("taraflar arasındaki
# uyuşmazlık...") ve yalın "indirim" / "inşaat" (şirket unvanlarında "... inşaat ltd. şti.") kelimeleri
# bilerek çıkarıldı: konu belirtmiyor, alt konu dağılımını şişiriyordu.
# Eşleşme KELİME BAŞINDA yapılır ((?<!\w) ile): "ayıp" artık "kayıp-kaçak" (elektrik faturası),
# "açıklayıp", "saptayıp", "olmayıp" içinde eşleşmez; ek almış biçimler (ayıplı, ayıptan) eşleşir.
import re as _re
_KW_RX = {ad: {k: _re.compile(r"(?<!\w)" + _re.escape(k)) for k in kws} for ad, (_, kws) in SUBTOPICS.items()}
GENEL = "genel_diger"


def tr_lower(s: str) -> str:
    s = unicodedata.normalize("NFKC", s)
    return s.replace("İ", "i").replace("I", "ı").lower()


def classify(text: str, min_score: float):
    """Dönüş: (alt_konu, skorlar, bilgi). bilgi: elle kontrol için ikinci olası konu,
    tetikleyen kelimeler (adet) ve ilk tetikleyici kelimenin çevresinden bir kesit."""
    low = tr_lower(text)
    head = low[:2000]
    n_words = max(len(low.split()), 500)
    skorlar, sayilar = {}, {}
    for ad, (agirlik, kws) in SUBTOPICS.items():
        sayilar[ad] = {k: len(_KW_RX[ad][k].findall(low)) + len(_KW_RX[ad][k].findall(head)) for k in kws}
        skorlar[ad] = sum(sayilar[ad].values()) * agirlik * 1000.0 / n_words
    sirali = sorted(skorlar, key=skorlar.get, reverse=True)
    en_iyi = sirali[0]
    ikinci = sirali[1] if skorlar[sirali[1]] > 0 else ""
    ilk3 = sorted(((k, v) for k, v in sayilar[en_iyi].items() if v), key=lambda kv: -kv[1])[:3]
    kesit = ""
    if ilk3:
        m = _KW_RX[en_iyi][ilk3[0][0]].search(low)
        poz = m.start() if m else 0
        kesit = " ".join(low[max(0, poz - 120): poz + 200].split())
    bilgi = {"ikinci": ikinci, "kelimeler": ", ".join(f"{k} x{v}" for k, v in ilk3), "kesit": kesit}
    secilen = GENEL if skorlar[en_iyi] < min_score else en_iyi
    return secilen, skorlar, bilgi


# ------------------------------------------------------------------ dil tespiti
def lang_of(text: str):
    if detect is None:
        return None
    n = len(text)
    pencereler = [text[:1500]]
    if n > 4500:
        m = n // 2
        pencereler += [text[m:m + 1500], text[-1500:]]
    oylar = Counter()
    for w in pencereler:
        try:
            oylar[detect(w)] += 1
        except Exception:  # noqa: BLE001
            pass
    return oylar.most_common(1)[0][0] if oylar else "und"


# ------------------------------------------------------------------ config'ten başlık / url
def base_id(doc_id: str) -> str:
    d = doc_id.split(":", 1)[-1]
    return re.sub(r"_chunk\d+$", "", d)


def parse_year(s):
    if not s:
        return None
    m = re.search(r"(19|20)\d{2}", str(s))
    return int(m.group(0)) if m else None


def build_lookup(cfg, rep):
    """title / url / yıl bilgisini önce reports/pdf_manifest.csv ve *_download_log.csv'den,
    bulunamazsa config.yaml'dan (varsa) alır. Anahtar: önek ve _chunkN'siz doküman kimliği."""
    L = {}

    man = rep / "pdf_manifest.csv"
    if man.exists():
        with open(man, encoding="utf-8-sig", newline="") as fh:
            for r in csv.DictReader(fh):
                bid = (r.get("doc_id") or "").split(":", 1)[-1].strip()
                if not bid:
                    continue
                title = (r.get("title") or "").strip() or None
                esas, karar, tarih = ((r.get(k) or "").strip() for k in ("esas_no", "karar_no", "karar_tarihi"))
                if not title and (r.get("kaynak") or "").strip() == "aym" and esas and karar:
                    title = f"Anayasa Mahkemesi, E.{esas}, K.{karar}" + (f" ({tarih})" if tarih else "")
                L[bid] = {"title": title, "url": None, "year": parse_year(tarih)}

    for lg in sorted(rep.glob("*_download_log.csv")):
        with open(lg, encoding="utf-8-sig", newline="") as fh:
            okuyucu = csv.DictReader(fh)
            if not okuyucu.fieldnames or "doc_id" not in okuyucu.fieldnames or not ({"url", "page_url"} & set(okuyucu.fieldnames)):
                continue
            for r in okuyucu:
                bid = (r.get("doc_id") or "").split(":", 1)[-1].strip()
                url = (r.get("url") or r.get("page_url") or "").strip()
                if bid and url:
                    L.setdefault(bid, {"title": None, "url": None, "year": None})
                    if not L[bid]["url"]:
                        L[bid]["url"] = url

    # ikincil kaynak: config.yaml (yapı farklıysa sessizce atlanır)
    try:
        for grup in ("mevzuat", "higm", "tbmm", "aym"):
            for d in (cfg.get(grup, {}) or {}).get("documents", []) or []:
                e = L.setdefault(d["id"], {"title": None, "url": None, "year": None})
                e["title"] = e["title"] or d.get("title")
                e["url"] = e["url"] or d.get("url")
                e["year"] = e["year"] or parse_year(d.get("karar_tarihi"))
    except (AttributeError, KeyError, TypeError):
        pass
    return L


YARGITAY_URL = "https://huggingface.co/datasets/mrfg/turkish-court-decisions"


def yargitay_title(r):
    parcalar = []
    court = r.get("court")
    if court:
        parcalar.append(court if "Yargıtay" in court else f"Yargıtay {court}")
    if r.get("esas_no"):
        parcalar.append(f"E. {r['esas_no']}")
    if r.get("karar_no"):
        parcalar.append(f"K. {r['karar_no']}")
    if r.get("karar_tarihi"):
        parcalar.append(f"T. {r['karar_tarihi']}")
    return ", ".join(parcalar) if parcalar else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="final dosyalarını gerçekten güncelle")
    ap.add_argument("--tokenizer", default="Qwen/Qwen2.5-7B-Instruct",
                    help="token_count için HF tokenizer adı (final modelin tokenizer'ı olmalı)")
    ap.add_argument("--no-tokens", action="store_true", help="token sayımını atla")
    ap.add_argument("--min-score", type=float, default=1.5,
                    help="bu yoğunluğun altında alt konu 'genel_diger' olur")
    ap.add_argument("--kontrol-n", type=int, default=60)
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()

    cfg = load_config()
    root = Path(__file__).resolve().parent.parent
    final = root / cfg["paths"]["final"]
    reports = root / cfg["paths"]["reports"]
    reports.mkdir(parents=True, exist_ok=True)
    lookup = build_lookup(cfg, reports)

    tok = None
    if not a.no_tokens:
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained(a.tokenizer)
        print(f"Tokenizer: {a.tokenizer}")
    if detect is None:
        print("UYARI: langdetect yok (pip install langdetect) -> dil tespiti atlandı")

    rows, tmp_dosyalar, ornek_gosterildi = [], {}, False
    for split in SPLITS:
        girdi = final / f"{split}.jsonl"
        if not girdi.exists():
            print(f"[YOK] {girdi}")
            continue
        tmp = final / f"{split}.jsonl.tmp"
        with open(girdi, encoding="utf-8") as fi, open(tmp, "w", encoding="utf-8") as fo:
            for satir in fi:
                satir = satir.strip()
                if not satir:
                    continue
                r = json.loads(satir)
                text = r.get("text") or ""
                bid = base_id(str(r.get("document_id", "")))
                info = lookup.get(bid, {})

                # türetilen alanlar
                r["char_count"] = len(text)
                if tok is not None:
                    r["token_count"] = len(tok.encode(text, add_special_tokens=False))
                r["language_detected"] = lang_of(text)
                r["subtopic"], _, bilgi = classify(text, a.min_score)

                # tamamlayıcı alanlar (sadece boşsa)
                if not r.get("title"):
                    r["title"] = info.get("title") or yargitay_title(r)
                if not r.get("url"):
                    r["url"] = info.get("url") or (YARGITAY_URL if "yargitay" in str(r.get("source", "")).lower() else None)
                if not r.get("publication_year"):
                    r["publication_year"] = (info.get("year") or r.get("year")
                                             or parse_year(r.get("karar_tarihi")))
                r["metadata_version"] = "v1.0"

                fo.write(json.dumps(r, ensure_ascii=False) + "\n")
                rows.append({"split": split, "base_id": bid, "document_id": r.get("document_id"),
                             "source": r.get("source", "bilinmiyor"), "lang": r["language_detected"],
                             "subtopic": r["subtopic"], "chars": len(text),
                             "tokens": r.get("token_count", 0), "head": text[:300].replace("\n", " "),
                             "has_title": bool(r.get("title")), "has_url": bool(r.get("url")),
                             "has_year": r.get("publication_year") is not None, "bilgi": bilgi})
                if not ornek_gosterildi:
                    ornek = {k: v for k, v in r.items() if k != "text"}
                    print("Örnek zenginleştirilmiş kayıt (text hariç):")
                    print(json.dumps(ornek, ensure_ascii=False, indent=2))
                    ornek_gosterildi = True
        tmp_dosyalar[split] = (girdi, tmp)

    # ---------------------------------------------------------------- raporlar
    def yaz(ad, basliklar, satirlar):
        with open(reports / ad, "w", encoding="utf-8-sig", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(basliklar)
            w.writerows(satirlar)

    dil = defaultdict(lambda: [set(), 0, 0, 0])
    alt = defaultdict(lambda: [set(), 0, 0, 0])
    for x in rows:
        for tablo, anahtar in ((dil, (x["lang"], x["source"])), (alt, (x["subtopic"], x["source"]))):
            tablo[anahtar][0].add(x["base_id"])
            tablo[anahtar][1] += 1
            tablo[anahtar][2] += x["chars"]
            tablo[anahtar][3] += x["tokens"]
    yaz("dil_dagilimi.csv", ["language_detected", "source", "benzersiz_dokuman", "kayit_chunk_dahil", "karakter", "token"],
        [[k[0], k[1], len(v[0]), v[1], v[2], v[3]] for k, v in sorted(dil.items(), key=lambda kv: str(kv[0]))])
    yaz("subtopic_dagilim.csv", ["subtopic", "source", "benzersiz_dokuman", "kayit_chunk_dahil", "karakter", "token"],
        [[k[0], k[1], len(v[0]), v[1], v[2], v[3]] for k, v in sorted(alt.items(), key=lambda kv: str(kv[0]))])

    rnd = random.Random(a.seed)
    gruplar = defaultdict(list)
    for x in rows:
        gruplar[x["subtopic"]].append(x)
    ornekler = []
    for ad in sorted(gruplar):  # her konudan en az 5 örnek: nadir konuların doğruluğu da ölçülsün
        ornekler += rnd.sample(gruplar[ad], min(5, len(gruplar[ad])))
    secili = {id(x) for x in ornekler}
    kalan = [x for x in rows if id(x) not in secili]
    ornekler += rnd.sample(kalan, max(0, min(a.kontrol_n - len(ornekler), len(kalan))))
    rnd.shuffle(ornekler)
    kontrol_ad = "subtopic_kontrol.csv"
    kontrol_yolu = reports / kontrol_ad
    if kontrol_yolu.exists():
        with open(kontrol_yolu, encoding="utf-8-sig", newline="") as fh:
            isaretli = any((v or "").strip() for r_ in csv.DictReader(fh)
                           for k_, v in r_.items() if k_ and k_.startswith("dogru_mu"))
        if isaretli:  # elle doldurulmuş dosyanın üzerine ASLA yazma
            kontrol_ad = "subtopic_kontrol_yeni.csv"
            print("UYARI: reports/subtopic_kontrol.csv'de işaretli satırlar var, üzerine yazılmadı. "
                  "Yeni örneklem subtopic_kontrol_yeni.csv dosyasına yazıldı.")
    yaz(kontrol_ad,
        ["document_id", "source", "atanan_subtopic", "ikinci_olasi", "tetikleyen_kelimeler", "kesit",
         "ilk_300_karakter", "dogru_mu (E/H)", "olmasi_gereken"],
        [[x["document_id"], x["source"], x["subtopic"], x["bilgi"]["ikinci"], x["bilgi"]["kelimeler"],
          x["bilgi"]["kesit"], x["head"], "", ""] for x in ornekler])

    # konsol özeti
    toplam = len(rows) or 1
    print(f"\nToplam kayıt (chunk dahil): {len(rows)}")
    d_say = Counter(x["lang"] for x in rows)
    d_char = defaultdict(int)
    for x in rows:
        d_char[x["lang"]] += x["chars"]
    t_char = sum(d_char.values()) or 1
    print("Dil dağılımı (kayıt % | karakter %):")
    for k, v in d_say.most_common():
        print(f"  {k}: {v} (%{100*v/toplam:.1f}) | %{100*d_char[k]/t_char:.1f}")
    print("Alt konu dağılımı (kayıt):")
    for k, v in Counter(x["subtopic"] for x in rows).most_common():
        print(f"  {k}: {v} (%{100*v/toplam:.1f})")
    print("Metadata doluluğu (kaynak: kayıt | title | url | publication_year):")
    for src in sorted({x["source"] for x in rows}):
        grup = [x for x in rows if x["source"] == src]
        n = len(grup)
        print(f"  {src}: {n} | %{100*sum(x['has_title'] for x in grup)/n:.0f} | "
              f"%{100*sum(x['has_url'] for x in grup)/n:.0f} | %{100*sum(x['has_year'] for x in grup)/n:.0f}")
    print("Raporlar: reports/dil_dagilimi.csv, subtopic_dagilim.csv, subtopic_kontrol.csv")

    # ---------------------------------------------------------------- uygula / temizle
    if a.apply:
        yedek = final / "_backup_before_enrich"
        yedek.mkdir(exist_ok=True)
        for split, (girdi, tmp) in tmp_dosyalar.items():
            hedef = yedek / girdi.name
            if not hedef.exists():
                shutil.copy2(girdi, hedef)
            tmp.replace(girdi)
        print(f"\nUYGULANDI. Orijinaller: {yedek}")
    else:
        for _, tmp in tmp_dosyalar.values():
            tmp.unlink(missing_ok=True)
        print("\nDRY-RUN: final dosyaları değişmedi. Uygulamak için --apply ekleyin.")


if __name__ == "__main__":
    main()