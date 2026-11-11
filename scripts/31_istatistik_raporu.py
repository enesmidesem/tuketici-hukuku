#!/usr/bin/env python
"""31_istatistik_raporu.py - vize istatistik raporunu (rehber bölüm 12) pipeline'ın GERÇEK çıktılarından üretir.

SALT-OKUNUR: hiçbir veri dosyasını değiştirmez. Sabit sayı içermez; veri değişince yeniden çalıştırılır.
Bütün girdiler isteğe bağlıdır: bir dosya yoksa ilgili bölüm "veri yok" der, script çökmez.

Okuduğu dosyalar (hepsi bu projenin kendi script'lerinin çıktısı):
  reports/sources.csv                                 (01 sources)        kaynak tablosu
  reports/{mevzuat,aym,higm,tbmm}_download_log.csv    (01)                ham doküman
  Yargıtay tarama istatistiği (config: yargitay.stats)(01 yargitay)       tarama + alan filtresi
  reports/{kaynak}_extract_log.csv, extract_summary_yargitay.json  (02)   extraction
  data/extracted, data/cleaned                        (02, 03)            ara aşama sayıları
  reports/{kaynak}_filter_log.csv, yargitay_filter_elenenler.csv  (04)    filtreleme nedenleri
  reports/yargitay_dedup_log.csv, dedup_summary.json, dedup_esik_duyarliligi.csv (05, 22)
  data/final/{train,validation,test}.jsonl            (06, 09, 17, 27)    final corpus
  data/instruction/raw_*.jsonl, removed/removed_auto.jsonl, reports/instruction_elenen.csv (11, 26, 28)
  data/final/instruction_v1.0.jsonl                   (28)                final instruction seti
  reports/corpus_kalite_ornek.csv, instruction_kalite_ornek.csv (29, 30)  elle kalite kontrolü
  reports/subtopic_kontrol.csv (17), dedup_inceleme.csv (22), pii_ozet.csv, pii_isim_kontrol.csv (19),
  reports/raw_verify.csv (20), tablo_supheli_sayfalar.csv (02)

Çıktılar:
  reports/istatistik_raporu.md    hocanın okuyacağı rapor
  reports/istatistik_ozet.json    aynı sayılar, makinece okunur (kartlar buradan doldurulur)
  reports/ornek_kayitlar.md       kaynak başına 2 corpus kaydı + görev türü başına 2 instruction örneği (kısaltılmış)

Kullanım (proje kök klasöründen):
  python scripts/31_istatistik_raporu.py --tokenizer-etiketi "Qwen/Qwen2.5-7B-Instruct"
  (--tokenizer-etiketi yalnızca rapora yazılan addır; token_count alanı 17_enrich_metadata.py'den gelir.)
"""
import argparse
import csv
import datetime
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
try:
    from common import load_config  # noqa: E402
    CFG = load_config() or {}
except Exception:  # noqa: BLE001  (config okunamazsa varsayılan yollar)
    CFG = {}

TXT_KAYNAKLAR = ["mevzuat", "tbmm", "aym", "higm"]
TUM_KAYNAKLAR = TXT_KAYNAKLAR + ["yargitay"]
SPLITS = ["train", "validation", "test"]
UYARILAR = []


# ------------------------------------------------------------------ yardımcılar
def turkcele(metin):
    """dedup_summary.json'daki ASCII yazılmış yöntem açıklamasını Türkçe karakterlerle gösterir."""
    if not metin:
        return metin
    for eski, yeni in (("gercek", "gerçek"), ("dogrulama", "doğrulama"), ("kisaya", "kısaya")):
        metin = metin.replace(eski, yeni)
    return metin

def yol(anahtar, varsayilan):
    return ROOT / ((CFG.get("paths") or {}).get(anahtar) or varsayilan)


def csv_oku(p):
    p = Path(p)
    if not p.exists():
        return None
    with open(p, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def json_oku(p):
    p = Path(p)
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return None


def jsonl(p):
    p = Path(p)
    if not p.exists():
        return
    with open(p, encoding="utf-8") as fh:
        for l in fh:
            if l.strip():
                yield json.loads(l)


def satir_say(p):
    p = Path(p)
    if not p.exists():
        return None
    with open(p, encoding="utf-8") as fh:
        return sum(1 for l in fh if l.strip())


def dosya_say(d, desen="*.txt"):
    d = Path(d)
    return len(list(d.glob(desen))) if d.exists() else None


def n(x):
    """Türkçe binlik ayraçlı tam sayı."""
    if x is None or x == "":
        return "veri yok"
    if isinstance(x, float) and not x.is_integer():
        return f"{x:,.1f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{int(x):,}".replace(",", ".")


def yuzde(a, b, ondalik=1):
    if not b:
        return "-"
    return f"%{100 * a / b:.{ondalik}f}".replace(".", ",")


def kisa(x):
    """42.800.000 -> 42,8M gibi."""
    if x is None:
        return "veri yok"
    if x >= 1_000_000:
        return f"{x / 1_000_000:.1f}M".replace(".", ",")
    if x >= 10_000:
        return f"{x / 1000:.1f} bin".replace(".", ",")
    return n(x)


def yuzdelik(xs, p):
    if not xs:
        return 0
    s = sorted(xs)
    k = (len(s) - 1) * p
    alt = int(k)
    ust = min(alt + 1, len(s) - 1)
    return s[alt] + (s[ust] - s[alt]) * (k - alt)


def dagilim(xs):
    if not xs:
        return None
    return dict(min=min(xs), medyan=statistics.median(xs), ortalama=sum(xs) / len(xs),
                p95=yuzdelik(xs, 0.95), maks=max(xs), n=len(xs), toplam=sum(xs))


def tablo(basliklar, satirlar):
    L = ["| " + " | ".join(basliklar) + " |", "|" + "---|" * len(basliklar)]
    for s in satirlar:
        L.append("| " + " | ".join(str(x) for x in s) + " |")
    return "\n".join(L)


def base_id(did):
    return re.sub(r"_chunk\d+$", "", str(did))


def kaynak_anahtari(src):
    s = str(src or "").lower()
    if "yargitay" in s or "yargıtay" in s:
        return "yargitay"
    for k in TXT_KAYNAKLAR:
        if s.startswith(k):
            return k
    return s or "bilinmiyor"


def ek(deger):
    v = (deger or "").strip().upper()
    return {"E": "E", "EVET": "E", "1": "E", "TRUE": "E", "H": "H", "HAYIR": "H", "0": "H",
            "FALSE": "H", "-": "-", "N/A": "-", "NA": "-"}.get(v)


def uyar(s):
    UYARILAR.append(s)


# ------------------------------------------------------------------ 1) erime akışı (kaynak bazında)
CONFIG_DISI = []   # indirme log'unda olup config'teki belge listesinde olmayan aday belgeler


def config_idleri(ad):
    """config.yaml'daki belge listesi; config okunamazsa None (o zaman log'daki her belge sayılır)."""
    docs = (CFG.get(ad) or {}).get("documents") if isinstance(CFG.get(ad), dict) else None
    return {str(d.get("id")) for d in docs} if docs else None


def erime(rep, raw, ext, cln):
    akis = {}
    elenme = Counter()          # (asama, neden) -> adet
    for ad in TXT_KAYNAKLAR:
        ids = config_idleri(ad)
        a = dict(ham=None, extraction_basarili=None, extraction_basarisiz=None, temizlik_sonrasi=None,
                 filtre_sonrasi=None, final_dosya=None, exact=0, near=0)
        dl = csv_oku(rep / f"{ad}_download_log.csv")
        if dl is not None and ids is not None:
            man = {str(r.get("doc_id", "")).split(":", 1)[-1]: r.get("status") for r in csv_oku(rep / "pdf_manifest.csv") or []}
            for r in dl:
                if r.get("doc_id") not in ids:
                    CONFIG_DISI.append(dict(kaynak=ad, doc_id=r.get("doc_id"), indirme=r.get("status"),
                                            extraction=man.get(r.get("doc_id"), "-")))
            dl = [r for r in dl if r.get("doc_id") in ids]
        if dl is not None:
            a["ham"] = sum(1 for r in dl if str(r.get("status", "")).startswith("ok"))
            for r in dl:
                if not str(r.get("status", "")).startswith("ok"):
                    elenme[("indirme (ham sayısına girmedi)", f"{ad}:{r.get('status')}")] += 1
        else:
            a["ham"] = dosya_say(raw / ad, "*.pdf")
        el = csv_oku(rep / f"{ad}_extract_log.csv")
        if el is not None:
            ok = [r for r in el if str(r.get("status", "")).startswith("ok")]
            a["extraction_basarili"] = len(ok)
            a["extraction_basarisiz"] = len(el) - len(ok)
            for r in el:
                st = str(r.get("status", ""))
                if not st.startswith("ok"):
                    elenme[("extraction", st.split(":")[0])] += 1
        a["temizlik_sonrasi"] = dosya_say(cln / ad)
        fl = csv_oku(rep / f"{ad}_filter_log.csv")
        if fl is not None:
            a["filtre_sonrasi"] = sum(1 for r in fl if r.get("karar") == "tutuldu")
            for r in fl:
                if r.get("karar") != "tutuldu":
                    elenme[("filtreleme", r.get("neden") or "bilinmiyor")] += 1
        a["final_dosya"] = dosya_say(yol("final", "data/final") / ad)
        akis[ad] = a

    # Yargıtay
    y = dict(ham=None, extraction_basarili=None, extraction_basarisiz=None, temizlik_sonrasi=None,
             filtre_sonrasi=None, final_dosya=None, exact=0, near=0)
    ycfg = CFG.get("yargitay") or {}
    stats = None
    for aday in [ycfg.get("stats"), "reports/yargitay_scan_stats.json", "reports/yargitay_download_stats.json"]:
        if aday and (ROOT / aday).exists():
            stats = json_oku(ROOT / aday)
            break
    raw_jsonl = ROOT / (ycfg.get("output") or "data/raw/yargitay/yargitay_tuketici_raw.jsonl")
    y["ham"] = satir_say(raw_jsonl) if raw_jsonl.exists() else (stats or {}).get("tutulan")
    ext_n = satir_say(ext / "yargitay_extracted.jsonl")
    es = json_oku(rep / "extract_summary_yargitay.json") or {}
    y["extraction_basarili"] = es.get("ok", ext_n)
    if y["ham"] is not None and y["extraction_basarili"] is not None:
        y["extraction_basarisiz"] = y["ham"] - y["extraction_basarili"]
        if y["extraction_basarisiz"]:
            elenme[("extraction", "too_short_after_extract")] += y["extraction_basarisiz"]
    y["temizlik_sonrasi"] = satir_say(cln / "yargitay_cleaned.jsonl")
    if y["temizlik_sonrasi"] is not None and y["extraction_basarili"] is not None:
        d = y["extraction_basarili"] - y["temizlik_sonrasi"]
        if d:
            elenme[("temizlik", "temizlik_sonrasi_cok_kisa")] += d
    fs = json_oku(rep / "filter_summary_yargitay.json")
    if fs:
        y["filtre_sonrasi"] = fs.get("tutuldu")
        for k, v in fs.items():
            if k != "tutuldu":
                elenme[("filtreleme", k)] += v
    else:
        y["filtre_sonrasi"] = satir_say(ROOT / "data/filtered/yargitay_filtered.jsonl")
    dlog = csv_oku(rep / "yargitay_dedup_log.csv") or []
    y["exact"] = sum(1 for r in dlog if "tam" in r.get("tur", ""))
    y["near"] = sum(1 for r in dlog if "yak" in r.get("tur", ""))
    if y["exact"]:
        elenme[("tekrar_ayiklama", "exact_duplicate")] += y["exact"]
    if y["near"]:
        elenme[("tekrar_ayiklama", "near_duplicate")] += y["near"]
    y["final_dosya"] = satir_say(yol("final", "data/final") / "yargitay_deduped.jsonl")
    akis["yargitay"] = y
    return akis, elenme, stats


# ------------------------------------------------------------------ 2) final corpus
def corpus_oku(final):
    kayitlar = []
    for s in SPLITS:
        for r in jsonl(final / f"{s}.jsonl"):
            t = r.get("text") or ""
            kayitlar.append(dict(
                split=s, document_id=r.get("document_id"), base=base_id(r.get("document_id")),
                kaynak=kaynak_anahtari(r.get("source")), source=r.get("source"),
                document_type=r.get("document_type") or "bilinmiyor",
                lang=r.get("language_detected") or r.get("language") or "bilinmiyor",
                subtopic=r.get("subtopic") or "etiketsiz",
                yil=r.get("publication_year"), title=bool(r.get("title")), url=bool(r.get("url")),
                karakter=len(t), kelime=len(t.split()), token=r.get("token_count"),
                ornek={k: v for k, v in r.items() if k != "text"}, metin_bas=t[:400],
            ))
    return kayitlar


def dokuman_bazli(kayitlar):
    d = {}
    for k in kayitlar:
        e = d.setdefault(k["base"], dict(kaynak=k["kaynak"], splitler=set(), karakter=0, kelime=0, token=0,
                                         token_eksik=False, parca=0, yil=k["yil"], title=k["title"],
                                         url=k["url"], document_type=k["document_type"]))
        e["splitler"].add(k["split"])
        e["karakter"] += k["karakter"]
        e["kelime"] += k["kelime"]
        e["parca"] += 1
        if k["token"] is None:
            e["token_eksik"] = True
        else:
            e["token"] += k["token"]
    return d


# ------------------------------------------------------------------ 3) instruction
def instruction_oku(final, ins_dir, rep):
    kayitlar = list(jsonl(final / "instruction_v1.0.jsonl"))
    split_dosya = {s: list(jsonl(final / f"instruction_{s}.jsonl")) for s in SPLITS}
    ham = 0
    ham_tur = Counter()
    for f in sorted(ins_dir.glob("raw_*.jsonl")):
        c = satir_say(f) or 0
        ham += c
        ham_tur[f.stem[4:]] += c
    removed = list(jsonl(ins_dir / "removed" / "removed_auto.jsonl"))
    elenen26 = csv_oku(rep / "instruction_elenen.csv")
    return kayitlar, split_dosya, ham, ham_tur, removed, elenen26


# ------------------------------------------------------------------ 4) elle kalite kontrolü
def kalite(rep, dosya, kimlik, kontroller, grup_alani):
    rows = csv_oku(rep / dosya)
    if rows is None:
        return None
    if not kontroller:
        haric = {kimlik, grup_alani, "hata_turu", "not", "split", "flags", "baglam_eklendi", "talimat", "cevap",
                 "kaynak_kesit", "source_document", "chunk_sayisi", "title", "url", "subtopic", "publication_year",
                 "language_detected", "karakter", "bas_500", "orta_500", "son_300", "task_type", "kaynak"}
        kontroller = [c for c in rows[0].keys() if c and c not in haric]
    gecerli = [r for r in rows if all(ek(r.get(k)) is not None for k in kontroller)]
    bos = [r for r in rows if not any((r.get(k) or "").strip() for k in kontroller)]
    sonuc = dict(orneklenen=len(rows), doldurulmus=len(gecerli), kontroller={}, hepsi_e=0, gruplar={},
                 hata_turu=Counter(), incelenmemis=len(bos),
                 incelenmemis_grup=dict(Counter(r.get(grup_alani, "?") for r in bos)))
    for k in kontroller:
        degerli = [r for r in gecerli if ek(r.get(k)) in ("E", "H")]
        sonuc["kontroller"][k] = (sum(ek(r.get(k)) == "E" for r in degerli), len(degerli))
    sonuc["hepsi_e"] = sum(all(ek(r.get(k)) in ("E", "-") for k in kontroller) for r in gecerli)
    g = defaultdict(list)
    for r in gecerli:
        g[r.get(grup_alani, "?")].append(r)
    for ad, rs in sorted(g.items()):
        sonuc["gruplar"][ad] = {k: (sum(ek(r.get(k)) == "E" for r in rs if ek(r.get(k)) in ("E", "H")),
                                    sum(1 for r in rs if ek(r.get(k)) in ("E", "H"))) for k in kontroller}
        sonuc["gruplar"][ad]["_n"] = len(rs)
    for r in gecerli:
        for t in re.split(r"[,;|]", r.get("hata_turu") or ""):
            if t.strip():
                sonuc["hata_turu"][t.strip().lower()] += 1
    hatali = len(rows) - len(gecerli) - len(bos)
    if hatali:
        uyar(f"{dosya}: {hatali} satır kısmen doldurulmuş ya da E/H/- dışında değer içeriyor, oranlara katılmadı.")
    return sonuc


def ek_kontrol_orani(rep, dosya, sutun_on_ek):
    rows = csv_oku(rep / dosya)
    if rows is None:
        return None
    sutun = next((c for c in rows[0].keys() if c and c.startswith(sutun_on_ek)), None)
    if not sutun:
        return None
    d = [ek(r.get(sutun)) for r in rows]
    return dict(toplam=len(rows), e=d.count("E"), h=d.count("H"), bos=sum(1 for x in d if x is None))


# ------------------------------------------------------------------ ana
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tokenizer-etiketi", default="token_count alanı",
                    help="rapora yazılacak tokenizer adı (token_count'u üreten tokenizer)")
    ap.add_argument("--esik-tek-kaynak", type=float, default=0.5)
    a = ap.parse_args()

    rep = yol("reports", "reports")
    raw, ext, cln = yol("raw", "data/raw"), yol("extracted", "data/extracted"), yol("cleaned", "data/cleaned")
    final = yol("final", "data/final")
    ins_dir = ROOT / "data" / "instruction"
    rep.mkdir(parents=True, exist_ok=True)
    J = {}          # json özet
    L = []          # markdown

    akis, elenme, ystats = erime(rep, raw, ext, cln)
    kay = corpus_oku(final)
    dok = dokuman_bazli(kay)
    kaynaklar_csv = csv_oku(rep / "sources.csv")

    # ---------------- toplamlar
    def topla(alan):
        v = [akis[k][alan] for k in TUM_KAYNAKLAR if akis[k][alan] is not None]
        return sum(v) if v else None

    ham = topla("ham")
    ext_ok, ext_fail = topla("extraction_basarili"), topla("extraction_basarisiz")
    filt = topla("filtre_sonrasi")
    exact, near = akis["yargitay"]["exact"], akis["yargitay"]["near"]
    final_dok = len(dok)
    final_kayit = len(kay)
    top_kelime = sum(k["kelime"] for k in kay)
    top_karakter = sum(k["karakter"] for k in kay)
    token_eksik = sum(1 for k in kay if k["token"] is None)
    top_token = sum(k["token"] for k in kay if k["token"] is not None)
    if token_eksik:
        uyar(f"{token_eksik} corpus kaydında token_count yok: 17_enrich_metadata.py --tokenizer ... --apply çalıştırılmalı.")
    tr_kar = sum(k["karakter"] for k in kay if k["lang"] == "tr")

    # tutarlılık: final corpus'taki doküman sayısı = pipeline'dan beklenen
    beklenen = {}
    for ad in TXT_KAYNAKLAR:
        beklenen[ad] = akis[ad]["filtre_sonrasi"]
    beklenen["yargitay"] = akis["yargitay"]["final_dosya"]
    gercek = Counter(e["kaynak"] for e in dok.values())
    for ad in TUM_KAYNAKLAR:
        if beklenen[ad] is not None and gercek.get(ad, 0) != beklenen[ad]:
            uyar(f"TUTARSIZLIK [{ad}]: pipeline sonunda {beklenen[ad]} doküman bekleniyor, final corpus'ta "
                 f"{gercek.get(ad, 0)} benzersiz doküman var (doküman sessizce kaybolmuş/eklenmiş olabilir).")
    if ystats and akis["yargitay"]["ham"] is not None and ystats.get("tutulan") not in (None, akis["yargitay"]["ham"]):
        uyar(f"Yargıtay ham jsonl satır sayısı ({akis['yargitay']['ham']}) tarama istatistiğindeki 'tutulan' "
             f"({ystats.get('tutulan')}) ile aynı değil.")

    # ---------------- kalite kontrol
    qc_c = kalite(rep, "corpus_kalite_ornek.csv", "document_id",
                  ["okunabilir", "domain", "header_temiz", "metadata"], "kaynak")
    qc_i = kalite(rep, "instruction_kalite_ornek.csv", "id",
                  ["talimat_anlasilir", "cevap_karsiliyor", "kaynakla_tutarli", "tur_dogru", "dil_uygun"], "task_type")

    # ---------------- instruction
    ins, ins_split, ins_ham, ins_ham_tur, removed, elenen26 = instruction_oku(final, ins_dir, rep)

    # ================================================================== RAPOR
    simdi = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    L.append("# İstatistik Raporu: Domain Corpus v1.0 ve Instruction Dataset v1.0\n")
    L.append(f"> `scripts/31_istatistik_raporu.py` ile {simdi} tarihinde üretildi. **Elle düzenlemeyin**; "
             "veri değişince script'i yeniden çalıştırın.\n")

    # ---- 1 özet
    L.append("## 1. Özet\n")
    qc_c_oran = yuzde(qc_c["hepsi_e"], qc_c["doldurulmus"]) if qc_c else "veri yok"
    qc_i_oran = yuzde(qc_i["hepsi_e"], qc_i["doldurulmus"]) if qc_i else "veri yok"
    ozet = [
        ("Veri kaynağı sayısı", n(len(kaynaklar_csv)) if kaynaklar_csv else "veri yok"),
        ("Ham doküman", n(ham)),
        ("Extraction başarılı", n(ext_ok)),
        ("Extraction başarısız", n(ext_fail)),
        ("Filtering sonrası", n(filt)),
        ("Exact duplicate (elenen)", n(exact)),
        ("Near duplicate (elenen)", n(near)),
        ("Final doküman", n(final_dok)),
        ("Final kayıt (chunk dahil)", n(final_kayit)),
        ("Toplam kelime", f"{kisa(top_kelime)} ({n(top_kelime)})"),
        ("Toplam karakter", f"{kisa(top_karakter)} ({n(top_karakter)})"),
        (f"Toplam token ({a.tokenizer_etiketi})", f"{kisa(top_token)} ({n(top_token)})"),
        ("Türkçe içerik (karakter payı)", yuzde(tr_kar, top_karakter)),
        ("Manuel kontrol örneği (corpus)", n(qc_c["doldurulmus"]) if qc_c else "veri yok"),
        ("Manuel kalite başarısı (corpus, tüm kontroller E)", qc_c_oran),
        ("Instruction örneği (final)", n(len(ins))),
        ("Instruction kontrol örneği", n(qc_i["doldurulmus"]) if qc_i else "veri yok"),
        ("Instruction kalite başarısı (tüm kontroller E)", qc_i_oran),
    ]
    L.append(tablo(["Özellik", "Değer"], ozet))
    L.append("\nNot: Ham → filtering aşamaları Yargıtay için alan taraması **sonrası** tutulan kararlardan başlar "
             "(tarama ayrıca Bölüm 2.1'de). Exact/near duplicate yalnızca Yargıtay kararlarına uygulanmıştır; "
             "mevzuat, TBMM, AYM ve HİGM belgeleri tek tek seçildiği için tekrar ayıklamaya girmez.\n")
    J["ozet"] = dict(kaynak_sayisi=len(kaynaklar_csv) if kaynaklar_csv else None, ham=ham, extraction_basarili=ext_ok,
                     extraction_basarisiz=ext_fail, filtre_sonrasi=filt, exact_duplicate=exact, near_duplicate=near,
                     final_dokuman=final_dok, final_kayit=final_kayit, toplam_kelime=top_kelime,
                     toplam_karakter=top_karakter, toplam_token=top_token, tokenizer=a.tokenizer_etiketi,
                     turkce_karakter_payi=round(tr_kar / top_karakter, 4) if top_karakter else None,
                     instruction_final=len(ins))

    # ---- 2 erime
    L.append("## 2. Verinin aşamalar boyunca azalması (erime akışı)\n")
    if ham is not None:
        dedup_sonrasi = (filt - exact - near) if filt is not None else None
        L.append(f"**{n(ham)} ham dokümandan extraction sonrası {n(ext_ok)}, temizleme ve filtreleme sonrası "
                 f"{n(filt)}, tekrar ayıklama sonrası {n(dedup_sonrasi)} doküman kaldı.** "
                 f"Final corpus'ta {n(final_dok)} benzersiz doküman ({n(final_kayit)} kayıt, chunk dahil) var.\n")
    satirlar = []
    for ad in TUM_KAYNAKLAR:
        x = akis[ad]
        son = x["final_dosya"] if ad == "yargitay" else x["filtre_sonrasi"]
        satirlar.append([ad, n(x["ham"]), n(x["extraction_basarili"]), n(x["temizlik_sonrasi"]),
                         n(x["filtre_sonrasi"]), n(x["exact"]) if ad == "yargitay" else "-",
                         n(x["near"]) if ad == "yargitay" else "-", n(son), n(gercek.get(ad, 0))])
    L.append(tablo(["Kaynak", "Ham", "Extraction OK", "Temizlik sonrası", "Filtre sonrası", "Exact dup",
                    "Near dup", "Pipeline sonu", "Final corpus (benzersiz)"], satirlar))
    J["erime"] = akis
    if CONFIG_DISI:
        L.append("\n**Pipeline'a alınmayan aday belgeler** (indirme log'unda var, `config.yaml` belge listesinde yok; "
                 "yukarıdaki sayımlara dahil değil):\n")
        L.append(tablo(["Kaynak", "Belge", "İndirme", "Extraction denemesi"],
                       [[x["kaynak"], x["doc_id"], x["indirme"], x["extraction"]] for x in CONFIG_DISI]))
        J["config_disi"] = CONFIG_DISI

    if ystats:
        L.append("\n### 2.1 Yargıtay alan taraması (ham veri öncesi)\n")
        L.append(f"Hugging Face veri setinde {n(ystats.get('taranan'))} karar tarandı, {n(ystats.get('tutulan'))} "
                 f"karar tüketici hukuku kriterlerini geçip ham veri olarak indirildi. "
                 f"Parametreler: `{json.dumps(ystats.get('parametreler', {}), ensure_ascii=False)}`\n")
        ned = ystats.get("nedenler") or {}
        L.append(tablo(["Neden", "Karar"], [[k, n(v)] for k, v in sorted(ned.items(), key=lambda kv: -kv[1])]))
        yd = ystats.get("yil_dagilimi") or {}
        if yd:
            L.append("\nYıla göre tutulan karar: " + ", ".join(f"{k}: {v}" for k, v in sorted(yd.items())))
        J["yargitay_tarama"] = ystats

    # ---- 3 elenme
    L.append("\n## 3. Elenme nedenleri (ham veriden sonra)\n")
    if elenme:
        L.append(tablo(["Aşama", "Neden", "Doküman"],
                       [[a_, b_, n(c_)] for (a_, b_), c_ in sorted(elenme.items(), key=lambda kv: -kv[1])]))
    else:
        L.append("veri yok")
    J["elenme"] = {f"{a_}:{b_}": c_ for (a_, b_), c_ in elenme.items()}
    ds = json_oku(rep / "dedup_summary.json")
    if ds:
        L.append(f"\nTekrar ayıklama yöntemi: {turkcele(ds.get('yontem'))}; Jaccard eşiği {ds.get('jaccard_esik')}, "
                 f"LSH aday eşiği {ds.get('aday_esik')}.")
        dl = csv_oku(rep / "yargitay_dedup_log.csv") or []
        jy = [float(r["jaccard"]) for r in dl if "yak" in r.get("tur", "") and r.get("jaccard")]
        if jy:
            L.append(f" Elenen yakın kopyaların Jaccard değerleri: min {min(jy):.3f}, medyan "
                     f"{statistics.median(jy):.3f}, maks {max(jy):.3f}.")
        J["dedup"] = ds
    du = csv_oku(rep / "dedup_esik_duyarliligi.csv")
    if du:
        L.append("\n\nEşik duyarlılığı (22_dedup_inceleme.py):\n")
        L.append(tablo(["Jaccard eşiği", "Elenecek yakın kopya"], [[r["esik"], r["elenen_yakin_kopya"]] for r in du]))
    di = ek_kontrol_orani(rep, "dedup_inceleme.csv", "gercekten_ayni_mi")
    if di:
        L.append(f"\nElle incelenen yakın kopya çifti: {di['toplam']}; gerçekten aynı (E): {di['e']}, "
                 f"farklı (H): {di['h']}, boş: {di['bos']}.")
        J["dedup_elle"] = di

    # ---- 4 uzunluk
    L.append("\n## 4. Doküman uzunluğu dağılımı\n")

    def dag_satir(ad, xs):
        d = dagilim(xs)
        if not d:
            return [ad, "-", "-", "-", "-", "-"]
        return [ad, n(d["min"]), n(round(d["medyan"])), n(round(d["ortalama"])), n(round(d["p95"])), n(d["maks"])]

    if dok:
        hepsi_token = not any(e["token_eksik"] for e in dok.values())
        L.append("**Benzersiz doküman bazında** (chunk'lar birleştirilmiş):\n")
        sat = [dag_satir("Karakter", [e["karakter"] for e in dok.values()]),
               dag_satir("Kelime", [e["kelime"] for e in dok.values()])]
        if hepsi_token:
            sat.append(dag_satir(f"Token", [e["token"] for e in dok.values()]))
        L.append(tablo(["Ölçü", "Min", "Medyan", "Ortalama", "95. yüzdelik", "Maks"], sat))
        L.append("\n**Kayıt bazında** (chunk'lanmış hâl, eğitime giren birim):\n")
        sat = [dag_satir("Karakter", [k["karakter"] for k in kay])]
        if not token_eksik:
            sat.append(dag_satir("Token", [k["token"] for k in kay]))
        L.append(tablo(["Ölçü", "Min", "Medyan", "Ortalama", "95. yüzdelik", "Maks"], sat))
        if hepsi_token:
            L.append("\n**Kaynağa göre token (doküman bazında):**\n")
            L.append(tablo(["Kaynak", "Min", "Medyan", "Ortalama", "95. yüzdelik", "Maks"],
                           [dag_satir(ad, [e["token"] for e in dok.values() if e["kaynak"] == ad])
                            for ad in TUM_KAYNAKLAR if gercek.get(ad)]))
        bolunen = sum(1 for e in dok.values() if e["parca"] > 1)
        L.append(f"\nChunk'a bölünen doküman: {n(bolunen)} (toplam {n(sum(e['parca'] for e in dok.values() if e['parca'] > 1))} parça).")
        J["uzunluk"] = dict(
            dokuman_karakter=dagilim([e["karakter"] for e in dok.values()]),
            dokuman_kelime=dagilim([e["kelime"] for e in dok.values()]),
            dokuman_token=dagilim([e["token"] for e in dok.values()]) if hepsi_token else None,
            kayit_token=dagilim([k["token"] for k in kay]) if not token_eksik else None,
            chunklanan_dokuman=bolunen)
    else:
        L.append("veri yok")

    # ---- 5 dil
    L.append("\n## 5. Dil dağılımı (`language_detected`)\n")
    if kay:
        dsay, dkar = Counter(k["lang"] for k in kay), Counter()
        for k in kay:
            dkar[k["lang"]] += k["karakter"]
        L.append(tablo(["Dil", "Kayıt", "Kayıt %", "Karakter", "Karakter %"],
                       [[d, n(c), yuzde(c, len(kay)), n(dkar[d]), yuzde(dkar[d], top_karakter)]
                        for d, c in dsay.most_common()]))
        tr_disi = [(k["document_id"], k["lang"]) for k in kay if k["lang"] != "tr"]
        if tr_disi:
            L.append("\nTürkçe dışı etiketlenen kayıtlar (ilk 10): " + ", ".join(f"`{d}` ({l})" for d, l in tr_disi[:10]))
        J["dil"] = {d: dict(kayit=c, karakter=dkar[d]) for d, c in dsay.items()}

    # ---- 6 kaynak
    L.append("\n## 6. Kaynak dağılımı\n")
    if kaynaklar_csv:
        L.append("**Kaynak tablosu (`reports/sources.csv`):**\n")
        L.append(tablo(["source_name", "type", "language", "document_count", "license", "notes"],
                       [[r.get("source_name"), r.get("type"), r.get("language"), r.get("document_count"),
                         r.get("license"), r.get("notes")] for r in kaynaklar_csv]))
        L.append("")
    if dok:
        tok_k = Counter()
        kar_k = Counter()
        for e in dok.values():
            tok_k[e["kaynak"]] += e["token"]
            kar_k[e["kaynak"]] += e["karakter"]
        L.append("**Final corpus'ta:**\n")
        L.append(tablo(["Kaynak", "Doküman", "Doküman %", "Karakter %", "Token", "Token %"],
                       [[ad, n(gercek[ad]), yuzde(gercek[ad], final_dok), yuzde(kar_k[ad], top_karakter),
                         n(tok_k[ad]), yuzde(tok_k[ad], top_token)] for ad, _ in gercek.most_common()]))
        for ad, c in gercek.items():
            if c / final_dok > a.esik_tek_kaynak:
                L.append(f"\n**Not:** `{ad}` dokümanların {yuzde(c, final_dok)}'ini oluşturuyor; bu yoğunluğun "
                         "gerekçesi DATASET_CARD.md'de (Kaynak dengesizliği ve gerekçesi) verilmiştir.")
        J["kaynak"] = {ad: dict(dokuman=gercek[ad], token=tok_k[ad], karakter=kar_k[ad]) for ad in gercek}

    # ---- 7 alt konu
    L.append("\n## 7. Alt konu dağılımı (`subtopic`, anahtar kelime heuristiği)\n")
    if kay:
        sk, st, skar = Counter(), Counter(), Counter()
        for k in kay:
            sk[k["subtopic"]] += 1
            st[k["subtopic"]] += k["token"] or 0
            skar[k["subtopic"]] += k["karakter"]
        L.append(tablo(["Alt konu", "Kayıt", "Kayıt %", "Karakter %", "Token %"],
                       [[s, n(c), yuzde(c, len(kay)), yuzde(skar[s], top_karakter), yuzde(st[s], top_token)]
                        for s, c in sk.most_common()]))
        kx = defaultdict(Counter)
        for k in kay:
            kx[k["subtopic"]][k["kaynak"]] += 1
        L.append("\n**Alt konu × kaynak (kayıt):**\n")
        kaynak_sira = [ad for ad in TUM_KAYNAKLAR if gercek.get(ad)]
        L.append(tablo(["Alt konu"] + kaynak_sira, [[s] + [n(kx[s][ad]) for ad in kaynak_sira] for s, _ in sk.most_common()]))
        sc = ek_kontrol_orani(rep, "subtopic_kontrol.csv", "dogru_mu")
        if sc:
            L.append(f"\nElle kontrol (`subtopic_kontrol.csv`): {sc['toplam']} örnekten doğru (E) {sc['e']}, yanlış (H) "
                     f"{sc['h']}, boş {sc['bos']}" + (f" → doğruluk {yuzde(sc['e'], sc['e'] + sc['h'])}." if sc['e'] + sc['h'] else "."))
            J["subtopic_elle"] = sc
        J["alt_konu"] = {s: dict(kayit=c, token=st[s], karakter=skar[s]) for s, c in sk.items()}

    # ---- 8 belge türü / yıl / metadata
    L.append("\n## 8. Belge türü, yayın yılı ve metadata doluluğu\n")
    if dok:
        bt = Counter(e["document_type"] for e in dok.values())
        L.append(tablo(["document_type", "Doküman", "%"], [[t, n(c), yuzde(c, final_dok)] for t, c in bt.most_common()]))

        def kova(y):
            try:
                y = int(y)
            except (TypeError, ValueError):
                return "yıl yok"
            if y < 2014:
                return "2014 öncesi (4077 dönemi)"
            if y < 2020:
                return "2014–2019"
            return "2020 ve sonrası"
        kv = Counter(kova(e["yil"]) for e in dok.values())
        L.append("\n**Yayın / karar yılı:**\n")
        L.append(tablo(["Dönem", "Doküman", "%"], [[k, n(kv[k]), yuzde(kv[k], final_dok)] for k in
                                                   ["2014 öncesi (4077 dönemi)", "2014–2019", "2020 ve sonrası", "yıl yok"] if kv[k]]))
        yillar = [int(e["yil"]) for e in dok.values() if str(e["yil"] or "").isdigit()]
        if yillar:
            L.append(f"\nEn eski {min(yillar)}, en yeni {max(yillar)}, medyan {int(statistics.median(yillar))}.")
        L.append("\n**Metadata doluluğu (kaynağa göre, doküman bazında):**\n")
        sat = []
        for ad in TUM_KAYNAKLAR:
            g = [e for e in dok.values() if e["kaynak"] == ad]
            if g:
                sat.append([ad, n(len(g)), yuzde(sum(e["title"] for e in g), len(g), 0),
                            yuzde(sum(e["url"] for e in g), len(g), 0),
                            yuzde(sum(e["yil"] is not None for e in g), len(g), 0)])
        L.append(tablo(["Kaynak", "Doküman", "title", "url", "publication_year"], sat))
        J["belge_turu"] = dict(bt)
        J["yil_donem"] = dict(kv)

    # ---- 9 split
    L.append("\n## 9. Train / validation / test (corpus)\n")
    if kay:
        sd, sk_, st_ = Counter(), Counter(), Counter()
        for e in dok.values():
            for s in e["splitler"]:
                sd[s] += 1
        for k in kay:
            sk_[k["split"]] += 1
            st_[k["split"]] += k["token"] or 0
        L.append(tablo(["Küme", "Doküman", "Doküman %", "Kayıt", "Token", "Token %"],
                       [[s, n(sd[s]), yuzde(sd[s], final_dok), n(sk_[s]), n(st_[s]), yuzde(st_[s], top_token)] for s in SPLITS]))
        kx = defaultdict(Counter)
        for e in dok.values():
            for s in e["splitler"]:
                kx[e["kaynak"]][s] += 1
        L.append("\n**Kaynağa göre (doküman):**\n")
        L.append(tablo(["Kaynak", "train", "validation", "test"],
                       [[ad] + [n(kx[ad][s]) for s in SPLITS] for ad in TUM_KAYNAKLAR if gercek.get(ad)]))
        cok = [b for b, e in dok.items() if len(e["splitler"]) > 1]
        L.append(f"\nBirden fazla kümeye düşen doküman (chunk'ları ayrı kümelerde): **{len(cok)}** (sıfır olmalı).")
        if cok:
            uyar(f"Corpus sızıntısı: {len(cok)} dokümanın parçaları farklı kümelerde. İlk 5: {cok[:5]}")
        sp = json_oku(rep / "split_summary.json")
        if sp:
            buyuk = [d for v in sp.values() if isinstance(v, dict) for d in v.get("zorunlu_train_buyuk", [])]
            if buyuk:
                L.append(f"\n300.000 karakterden uzun olduğu için zorunlu train'e alınan doküman: {', '.join(f'`{b}`' for b in buyuk)}.")
        J["split"] = {s: dict(dokuman=sd[s], kayit=sk_[s], token=st_[s]) for s in SPLITS}
        J["split_sizinti_dokuman"] = len(cok)

    # ---- 10 instruction
    L.append("\n## 10. Instruction Dataset\n")
    if ins:
        kaynaksiz = sum(1 for r in ins if not r.get("source_document"))
        ver = sum(1 for r in ins if r.get("verified") is True)
        kaynak_dok = {r.get("source_document") for r in ins if r.get("source_document")}
        el_ned = Counter(r.get("elenme_nedeni", "?") for r in removed)
        L.append(tablo(["Özellik", "Değer"], [
            ["Ham üretim (data/instruction/raw_*.jsonl)", n(ins_ham)],
            ["26_remove_suspicious ile çıkarılan (atıf doğrulanamadı)", n(len(elenen26)) if elenen26 is not None else "veri yok"],
            ["28_build otomatik elenen", n(len(removed))],
            ["Final örnek", n(len(ins))],
            ["Farklı kaynak doküman", n(len(kaynak_dok))],
            ["Kaynağı boş örnek", n(kaynaksiz)],
            ["verified = true", f"{n(ver)} ({yuzde(ver, len(ins))})"],
        ]))
        if ins_ham and elenen26 is not None:
            L.append("\nNot: `raw_*.jsonl` 26_remove_suspicious --apply sonrası hâlidir; o adımda çıkarılanlar ham sayıya dahil değildir.")
        if el_ned:
            L.append("\n**Otomatik elenme nedenleri (28):** " + ", ".join(f"{k}: {v}" for k, v in el_ned.most_common()))

        L.append("\n### 10.1 Görev türü dağılımı\n")
        tt = Counter(r.get("task_type") for r in ins)
        tts = defaultdict(Counter)
        for r in ins:
            tts[r.get("task_type")][r.get("split")] += 1
        L.append(tablo(["Görev türü", "Ham", "Final", "%", "train", "validation", "test"],
                       [[t, n(ins_ham_tur.get(t, 0)), n(c), yuzde(c, len(ins)), n(tts[t]["train"]),
                         n(tts[t]["validation"]), n(tts[t]["test"])] for t, c in tt.most_common()]))
        en = tt.most_common(1)[0]
        if en[1] / len(ins) > 0.5:
            L.append(f"\n**Not:** `{en[0]}` örneklerin yarısından fazlası.")

        L.append("\n### 10.2 Üretim yöntemi, doğrulama ve bayraklar\n")
        L.append("- Üretim yöntemi: " + ", ".join(f"`{g}`: {n(c)}" for g, c in Counter(r.get("generation_method") for r in ins).most_common()))
        L.append("- Atıf kontrolü (25_verify_citations): " + ", ".join(f"{d}: {n(c)}" for d, c in Counter(r.get("atif_kontrol") for r in ins).most_common()))
        bg = sum(1 for r in ins if r.get("baglam_eklendi"))
        L.append(f"- Talimatına kaynak metin eklenen (bağlamlı) örnek: {n(bg)} ({yuzde(bg, len(ins))})")
        fl = Counter(f for r in ins for f in (r.get("flags") or []))
        L.append("- Yumuşak bayraklar: " + (", ".join(f"{f}: {n(c)}" for f, c in fl.most_common()) or "yok"))
        if any("source_document_orijinal" in r for r in ins):
            L.append(f"- Kaynağı dedup temsilcisine eşlenen (24_remap): {n(sum(1 for r in ins if r.get('source_document_orijinal')))}")

        L.append("\n### 10.3 Uzunluklar\n")
        ti = [len((r.get("instruction_orijinal") or r.get("instruction") or "").split()) for r in ins]
        tg = [len((r.get("instruction") or "").split()) for r in ins]
        tr_ = [len((r.get("response") or "").split()) for r in ins]
        sat = [dag_satir("Talimat (bağlamsız, kelime)", ti), dag_satir("Talimat (modele giden, kelime)", tg),
               dag_satir("Cevap (kelime)", tr_)]
        if all(r.get("token_count") is not None for r in ins):
            sat.append(dag_satir("Örnek toplam token", [r["token_count"] for r in ins]))
        L.append(tablo(["Ölçü", "Min", "Medyan", "Ortalama", "95. yüzdelik", "Maks"], sat))
        L.append("\n**Görev türüne göre cevap uzunluğu (kelime, medyan / maks):** " + ", ".join(
            f"{t}: {int(statistics.median([len((r.get('response') or '').split()) for r in ins if r.get('task_type') == t]))} / "
            f"{max(len((r.get('response') or '').split()) for r in ins if r.get('task_type') == t)}" for t, _ in tt.most_common()))
        def ktur(sd):
            sd = str(sd or "")
            return sd.split(":", 1)[0] if ":" in sd else "?"
        gx = defaultdict(Counter)
        for r in ins:
            gx[r.get("task_type")][ktur(r.get("source_document"))] += 1
        turler = sorted({t for c in gx.values() for t in c})
        L.append("\n**Görev türü × kaynak türü (örnek):**\n")
        L.append(tablo(["Görev türü"] + turler, [[t] + [n(gx[t][k]) for k in turler] for t, _ in tt.most_common()]))
        J.setdefault("instruction_gorev_kaynak", {t: dict(c) for t, c in gx.items()})
        per = Counter(r.get("source_document") for r in ins if r.get("source_document"))
        L.append(f"\nKaynak doküman başına örnek: medyan {int(statistics.median(per.values()))}, maks {max(per.values())}.")
        L.append(" Kaynak türüne göre örnek: " + ", ".join(
            f"{t}: {n(c)}" for t, c in Counter(kaynak_anahtari(str(r.get('source_document', '')).split(':')[0]
                                                if ':' in str(r.get('source_document', '')) else 'yargitay')
                                                for r in ins if r.get("task_type") != "kapsam_disi").most_common()) + " (kapsam_disi hariç).")

        L.append("\n### 10.4 Bölme ve sızıntı kontrolü\n")
        ss = Counter(r.get("split") for r in ins)
        L.append(tablo(["Küme", "Örnek", "%", "Dosyadaki satır"],
                       [[s, n(ss[s]), yuzde(ss[s], len(ins)), n(len(ins_split[s]))] for s in SPLITS]))
        kaynak_split = defaultdict(set)
        for r in ins:
            if r.get("source_document"):
                kaynak_split[r["source_document"]].add(r.get("split"))
        coklu = [k for k, v in kaynak_split.items() if len(v) > 1]
        corpus_split = {}
        for b, e in dok.items():
            if len(e["splitler"]) == 1:
                corpus_split[b] = next(iter(e["splitler"]))
        uyumsuz = [r.get("id") for r in ins if r.get("task_type") != "kapsam_disi" and r.get("source_document") in corpus_split
                   and corpus_split[r["source_document"]] != r.get("split")]
        idler = Counter(r.get("id") for r in ins)
        tekrar_id = [i for i, c in idler.items() if c > 1]
        dosya_tutarsiz = sum(1 for s in SPLITS if ins_split[s] and len(ins_split[s]) != ss[s])
        L.append("")
        L.append(tablo(["Kontrol", "Sonuç", "Beklenen"], [
            ["Birden fazla kümeye düşen kaynak doküman", n(len(coklu)), "0"],
            ["Corpus bölmesiyle uyuşmayan örnek (kapsam_disi hariç)", n(len(uyumsuz)), "0"],
            ["Tekrarlı örnek kimliği", n(len(tekrar_id)), "0"],
            ["instruction_{split}.jsonl ile split alanı uyuşmayan küme", n(dosya_tutarsiz), "0"],
        ]))
        if coklu:
            uyar(f"Instruction sızıntısı: {len(coklu)} kaynak doküman birden fazla kümede. İlk 5: {coklu[:5]}")
        if uyumsuz:
            uyar(f"{len(uyumsuz)} instruction örneği corpus bölmesiyle uyuşmuyor. İlk 5: {uyumsuz[:5]}")
        if tekrar_id:
            uyar(f"{len(tekrar_id)} tekrarlı instruction id. İlk 5: {tekrar_id[:5]}")
        kd = [r for r in ins if r.get("task_type") == "kapsam_disi"]
        if kd:
            L.append(f"\nNot: {n(len(kd))} kapsam_disi örneğinin kaynak dokümanı içeriksel değildir (üretimde metin verilmedi); "
                     f"bölmeleri kayıttaki source_document'a göre yapılmıştır.")
        J["instruction"] = dict(ham=ins_ham, elenen_26=len(elenen26) if elenen26 is not None else None,
                                elenen_28=len(removed), elenen_28_neden=dict(el_ned), final=len(ins),
                                kaynak_dokuman=len(kaynak_dok), verified=ver, gorev=dict(tt),
                                split=dict(ss), coklu_kume_kaynak=len(coklu), corpus_uyumsuz=len(uyumsuz),
                                tekrar_id=len(tekrar_id), baglam_eklendi=bg, bayrak=dict(fl))
    else:
        L.append("veri yok (`data/final/instruction_v1.0.jsonl` bulunamadı; önce 28_build_instruction_dataset.py)")

    # ---- 11 kalite
    L.append("\n## 11. Elle kalite kontrolü özeti\n")
    for baslik, qc, grup in (("Corpus (`reports/corpus_kalite_ornek.csv`)", qc_c, "Kaynak"),
                             ("Instruction (`reports/instruction_kalite_ornek.csv`)", qc_i, "Görev türü")):
        L.append(f"### {baslik}\n")
        if not qc:
            L.append("veri yok\n")
            continue
        L.append(f"Örneklenen {qc['orneklenen']}, elle incelenen {qc['doldurulmus']}.")
        if qc["incelenmemis"]:
            L.append(f" İncelenmemiş {qc['incelenmemis']} satır: " +
                     ", ".join(f"{g}: {c}" for g, c in sorted(qc["incelenmemis_grup"].items())) + ".")
        L.append("")
        sat = [[k, f"{e}/{t}", yuzde(e, t)] for k, (e, t) in qc["kontroller"].items()]
        sat.append(["**Tüm kontrollerden geçen (örnek bazında)**", f"{qc['hepsi_e']}/{qc['doldurulmus']}",
                    yuzde(qc["hepsi_e"], qc["doldurulmus"])])
        L.append(tablo(["Kontrol", "Başarılı", "Oran"], sat))
        ks = list(qc["kontroller"])
        L.append(f"\n**{grup} bazında:**\n")
        L.append(tablo([grup, "n"] + ks, [[g, v["_n"]] + [f"{v[k][0]}/{v[k][1]}" if v[k][1] else "-" for k in ks]
                                          for g, v in qc["gruplar"].items()]))
        if qc["hata_turu"]:
            L.append("\n**Hata türleri:** " + ", ".join(f"{t}: {c}" for t, c in qc["hata_turu"].most_common()))
        L.append("")
    J["kalite_corpus"] = {k: (v if not isinstance(v, Counter) else dict(v)) for k, v in (qc_c or {}).items()}
    J["kalite_instruction"] = {k: (v if not isinstance(v, Counter) else dict(v)) for k, v in (qc_i or {}).items()}

    # ---- 12 diğer otomatik kontroller
    L.append("## 12. Diğer otomatik kontroller\n")
    rv = csv_oku(rep / "raw_verify.csv")
    if rv:
        L.append("- Ham dosya bütünlüğü (20_verify_raw): " + ", ".join(f"{d}: {c}" for d, c in Counter(r["durum"] for r in rv).most_common()))
    po = csv_oku(rep / "pii_ozet.csv")
    if po:
        kumeler, bulgular = {}, defaultdict(list)
        for r in po:
            kumeler[r["kume"]] = r["taranan_kayit"]
            if r["tur"] not in ("-", "") and str(r["bulgu"]).strip() not in ("", "0"):
                bulgular[r["kume"]].append(f"{ {'email': 'e-posta'}.get(r['tur'], r['tur'])} {r['bulgu']}")
        L.append("- Kişisel veri taraması (19_pii_scan; e-posta, cep telefonu, TCKN, IBAN):")
        L.append("")
        L.append(tablo(["Küme", "Taranan kayıt", "Eşleşme"],
                       [[k, n(int(v)), ", ".join(bulgular[k]) or "yok"] for k, v in kumeler.items()]))
        L.append("")
    pi = ek_kontrol_orani(rep, "pii_isim_kontrol.csv", "gercek_isim_var_mi")
    if pi:
        L.append(f"- Yargıtay isim kontrolü (elle): {pi['toplam']} kararda gerçek isim var (E) {pi['e']}, yok (H) {pi['h']}, boş {pi['bos']}")
    ts = csv_oku(rep / "tablo_supheli_sayfalar.csv")
    if ts is not None:
        L.append(f"- Tablo şüpheli sayfa (02_extract): {len(ts)} sayfa, {len({(r.get('kaynak'), r['doc_id']) for r in ts})} belgede")
    bozuk = sum(1 for k in kay if len(re.findall("[ðþýÝÞÐ�]", k["metin_bas"])) >= 3)
    L.append(f"- Boş metinli corpus kaydı: {sum(1 for k in kay if k['karakter'] == 0)}; "
             f"ilk 400 karakterinde 3+ bozuk kodlama harfi olan kayıt: {bozuk}")
    L.append(f"- Tekrarlı document_id (kayıt düzeyinde): {sum(1 for _, c in Counter(k['document_id'] for k in kay).items() if c > 1)}")

    # ---- uyarılar
    L.append("\n## Uyarılar\n")
    L.append("\n".join(f"- **UYARI:** {u}" for u in UYARILAR) if UYARILAR else "Uyarı yok.")
    J["uyarilar"] = UYARILAR

    (rep / "istatistik_raporu.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    (rep / "istatistik_ozet.json").write_text(json.dumps(J, ensure_ascii=False, indent=2, default=lambda o: sorted(o) if isinstance(o, set) else str(o)), encoding="utf-8")

    # ---- örnek kayıtlar (kartlardaki format örnekleri için)
    O = ["# Örnek kayıtlar (kısaltılmış)\n", "## Corpus\n"]
    for ad in TUM_KAYNAKLAR:
        for k in [k for k in kay if k["kaynak"] == ad][:2]:
            O.append(f"### {ad}: `{k['document_id']}`\n\n```json\n{json.dumps(k['ornek'], ensure_ascii=False, indent=2)}\n```\n")
            O.append("Metnin ilk 400 karakteri:\n\n```\n" + k["metin_bas"] + "\n```\n")
    O.append("## Instruction\n")
    gor = defaultdict(list)
    for r in ins:
        gor[r.get("task_type")].append(r)
    for t, rs in sorted(gor.items()):
        for r in rs[:2]:
            kopya = {k: v for k, v in r.items() if k not in ("messages",)}
            kopya["instruction"] = (kopya.get("instruction") or "")[:500]
            kopya["response"] = (kopya.get("response") or "")[:800]
            O.append(f"### {t}: `{r.get('id')}`\n\n```json\n{json.dumps(kopya, ensure_ascii=False, indent=2)}\n```\n")
    (rep / "ornek_kayitlar.md").write_text("\n".join(O), encoding="utf-8")

    print(f"Final doküman: {final_dok} | kayıt: {final_kayit} | token: {top_token} | instruction: {len(ins)}")
    print(f"Uyarı: {len(UYARILAR)}")
    for u in UYARILAR:
        print("  UYARI:", u)
    print("Yazıldı: reports/istatistik_raporu.md, reports/istatistik_ozet.json, reports/ornek_kayitlar.md")


if __name__ == "__main__":
    main()
