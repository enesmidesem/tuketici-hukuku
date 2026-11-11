#!/usr/bin/env python
"""28_build_instruction_dataset.py - ham instruction dosyalarını (data/instruction/raw_*.jsonl)
derler, otomatik kontrollerden geçirir, source_document'a göre train/val/test'e böler ve rapor üretir.

Girdi : data/instruction/raw_*.jsonl   (yedek klasörleri okunmaz)
Çıktı : data/final/instruction_v1.0.jsonl                (tüm örnekler, "split" alanıyla)
        data/final/instruction_train.jsonl / _validation.jsonl / _test.jsonl
        data/instruction/removed/removed_auto.jsonl      (elenenler + elenme_nedeni)
        reports/instruction_istatistik.md                (özet rapor)
        reports/instruction_kategori_dagilimi.csv        (kategori x split, hedefle karşılaştırma)

Kayıt biçimi: id, task_type, source_document, split, instruction, response,
              messages [{role:user},{role:assistant}], generation_method, verified, verified_by,
              atif_kontrol, flags.

SERT elemeler (örnek setten çıkar, nedeni kaydedilir):
  bos_alan, id_tekrar, kaynak_eksik, kaynak_corpusta_yok, atif_supheli (atif_supheli_v2 == True),
  bozuk_karakter (>=3 şüpheli harf), talimat_kaynak_tekrar (aynı talimat + aynı kaynak)
YUMUŞAK bayraklar (örnek kalır, "flags" alanına ve rapora yazılır):
  baglam_bagimli   : talimat bir metne/karara gönderme yapıyor ("metne göre", "bu kararı özetle",
                     "aşağıdaki metin"...) ama talimatın içinde metin yok (kısa) -> model cevaplayamaz
  yalin_sayi_cevap : cevap yalnızca sayı/birimden ibaret ("10.000, TL")
  cok_kisa_cevap   : cevap 25 karakterden kısa
  cok_uzun_cevap   : cevap 4000 karakterden uzun
  ayni_talimat_tekrar : aynı talimat metni 5+ kez geçiyor (ör. "Bu kararı özetle")
  meta_talimat     : baglam_bagimli'nın alt kümesi: talimat kullanıcı sorusu değil üretim yönergesi
                     ("Aşağıdaki hukuki metne dayanarak ... durum KURGULA")
Cevabı "Metne göre…", "Metindeki olayda…" gibi kullanıcının görmediği bir metne dayanan (talimatı kısa) örnekler
de baglam_bagimli sayılır (kapsam_disi hariç).
karar_ozet örnekleri talimatta metin yoksa HER ZAMAN baglam_bagimli sayılır (özetlenecek karar verilmeden
özet istenemez; talimat kalıpları çok çeşitli olduğu için regex'e bırakılmaz).
--kaynak-dogrula GÖREV...: bu görevlerde bağlam eklenmeyen örneklerin cevabı da üretimde modele verilen kaynak
  kesite (ilk --baglam-karakter karakter) karşı doğrulanır (sayı + kök kapsama); desteklenmeyen elenir.
  Elle doğrulanmış (bütün kontrolleri E) örnekler otomatik destek elemelerinden muaftır.
  Elle bakılan örnekler için otomatik ölçü ile elle işaret reports/instruction_destek_dogrulama.csv'ye yazılır.
--elle-kontrol CSV [CSV...]: 30_instruction_kalite_ornek.py ile elle işaretlenmiş dosya(lar). En az bir kontrolü H olan
  örnek setten çıkarılır (neden: elle_kontrol_hatali); bütün kontrolleri E (kaynakla_tutarli için "-" de
  geçerli) olan örnek verified=true, verified_by=--dogrulayan olur. Boş (incelenmemiş) satırlar yok sayılır.
İstenirse --baglam-bagimli-cikar / --yalin-sayi-cikar ile bu bayraklar da sert elemeye çevrilir.

--baglam-ekle (Seçenek A): baglam_bagimli örneklerin talimatına kaynak dokümanın ilk
--baglam-karakter (varsayılan 3000; karar_ozet için --baglam-karakter-ozet, varsayılan 6000)
karakteri "Metin:" olarak eklenir. Cevap kesitte DESTEKLENMİYORSA
örnek elenir: cevaptaki >=2 haneli sayılar kesitte geçmeli (üretken görevlerde bu kontrol yok) ve
cevaptaki 5+ harfli kelimelerin kök (ilk 5 harf) kapsaması --destek-esik (0.5; üretken görevlerde
--destek-esik-uretken 0.25) üzerinde olmalı. Ham dosyalara dokunulmaz; orijinal talimat
`instruction_orijinal` alanında saklanır. Ayrıca "10.000, TL" biçimindeki cevaplar "10.000 TL" yapılır
(tutar aynı kalır, kayıtta `cevap_duzeltildi`).

Split: varsayılan olarak corpus'taki bölünmeyle UYUMLU (örneğin kaynağı corpus-test'teyse örnek de
test'tir). Böylece CPT'de görülmeyen dokümanlardan üretilen örnekler SFT'de de test olur
(iki aşamada da sızıntı yok). Corpus'ta bulunmayan kaynaklar için sabit seed'li hash kullanılır.
--bagimsiz-bol: corpus'u yok sayıp tüm kaynakları 90/5/5 hash ile böler. Aynı source_document'tan
üretilen örnekler her zaman aynı kümededir. Script yeniden çalıştırılabilir: mevcut örnekler aynı
kümede kalır, yeni örnekler eklenir.

Hedef dağılım (isteğe bağlı): data/instruction/hedef_dagilim.json  {"kategori": hedef_sayi, ...}

Kullanım:
  python scripts/28_build_instruction_dataset.py                 # sadece ölç
  python scripts/28_build_instruction_dataset.py --baglam-ekle   # Seçenek A
  python scripts/28_build_instruction_dataset.py --baglam-ekle --tokenizer Qwen/Qwen2.5-7B-Instruct
"""
import argparse
import csv
import glob
import hashlib
import json
import re
import statistics
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import load_config  # noqa: E402

BOZUK_RX = re.compile("[ðþýÝÞÐ\ufffd]")
BAGLAM_RX = re.compile(
    r"(karar metnini|bu kararda|kararın (konusunu|sonucunu)|kararı (kısaca|kısa)|"
    r"(metne göre|metne dayanarak|metinde|metindeki|bu kararı özetle|kararı özetle|bu kararın özeti|"
    r"verilen metin|verilen karar|bu metin|bu metni|bu belge|belgede|bu kararı|bu karara|bu kararın|söz konusu karar|"
    r"(aşağıdaki|yukarıdaki) (hukuki|yargıtay|karar|metin|belge|mahkeme|kanun|düzenleme)))")
META_RX = re.compile(r"(kurgula|senaryo oluştur|senaryo kurgula|örnek bir senaryo)")
YALIN_SAYI_RX = re.compile(r"^[\W_]*[\d.,]+[\W_]*(tl|₺|gün|ay|yıl|hafta|%|adet|lira)?[\W_]*$", re.IGNORECASE)
OZEL_RX = re.compile(
    r"(davacı|davalı|ıslah|dava dilekçe|hakem heyet|vekili|müvekkil|hükmedil|"
    r"talep ettiği|karar verilen|iptali istenen|milletvekili|kaymakamlığ)")
TUTAR_TARIH_RX = re.compile(r"(tl|₺|lira|\d{1,2}\.\d{1,2}\.\d{4})", re.IGNORECASE)
# Cevap tarafında kaynağa gönderme: talimat bağlamsız ("Açık ayıp nedir?") ama cevap "Metne göre…",
# "Metindeki olayda…" diye kullanıcının görmediği bir metne dayanıyor. Bu örnekler de baglam_bagimli sayılır;
# --baglam-ekle ile kaynak kesit eklenir, cevap kesitte desteklenmiyorsa elenir.
CEVAP_METIN_RX = re.compile(
    r"\bmetin(de|deki|e göre|den|e dayan)|\bmetne (göre|dayan)|\bbu metin|\bverilen metin|"
    r"davaya konu (olay|uyuşmazlık)|somut olayda|\bmetindeki olay"
)
BAGLAM_KISA_SINIR = 350      # bundan uzun talimatta metin gömülü sayılır
KISA_CEVAP, UZUN_CEVAP = 25, 4000
TEKRAR_TALIMAT_SINIR = 5


def tr_lower(s):
    return unicodedata.normalize("NFKC", s).replace("İ", "i").replace("I", "ı").lower()


def norm(s):
    return re.sub(r"\s+", " ", re.sub(r"[\W_]+", " ", tr_lower(s))).strip()


def yuzdelik(xs, p):
    if not xs:
        return 0
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(p / 100 * (len(xs) - 1))))]


def chunk_no(did):
    m = re.search(r"_chunk(\d+)", did)
    return int(m.group(1)) if m else 0


def baglam_kes(metin, n):
    if len(metin) <= n:
        return metin
    kes = metin[:n]
    return kes[:kes.rfind(" ")] if " " in kes else kes


def destek(cevap, ctx, sayi_kontrol=True):
    """Cevabın kaynak kesitinde desteklenip desteklenmediği.
    sayi_eksik: cevaptaki >=2 haneli sayılardan kesitte geçmeyenler.
    kapsama   : cevaptaki 5+ harfli kelimelerin (ilk 5 harf = kök) kesitte bulunma oranı."""
    ctx_n = norm(ctx)
    sayi_eksik = []
    if sayi_kontrol:
        for tok in set(re.findall(r"\d[\d.,/]*\d", cevap)):
            if len(re.sub(r"\D", "", tok)) >= 2 and tok not in KANUN_NO_HARIC and norm(tok) not in ctx_n:
                sayi_eksik.append(tok)
    kokler = {w[:5] for w in norm(cevap).split() if len(w) >= 5}
    ctx_kokler = {w[:5] for w in ctx_n.split() if len(w) >= 5}
    kapsama = len(kokler & ctx_kokler) / len(kokler) if kokler else 1.0
    return sayi_eksik, kapsama


# Olay KURGULAYAN görevler: prompt modelden kaynakta olmayan bir tüketici olayı uydurmasını ister, bu yüzden
# cevabın kelimeleri kaynakta daha az geçer. Bu görevlerde --destek-esik-uretken kullanılır ve sayı kontrolü
# yapılmaz. durum_hak_cozum'un eklenmesinin gerekçesi: elle kontrolde "kaynakla tutarlı" işaretlenen 20 örneğin
# 8'i 0,5 eşiğinde elenecekti (reports/instruction_destek_dogrulama.csv).
URETKEN_GOREVLER = {"senaryo_analiz", "durum_hak_cozum"}
# Cevapta kanunun adı olarak geçen numaralar sayı kontrolüne girmez ("6502 sayılı Kanun" her cevapta geçebilir,
# kaynak kesitin ilk 3.000 karakterinde geçmeyebilir).
KANUN_NO_HARIC = {"6502", "4077"}

SAYI_TL_RX = re.compile(r"^\s*([\d.]+),\s*(TL|₺)\s*$", re.IGNORECASE)


def hash_bolum(kid, seed):
    h = int(hashlib.sha256(f"{seed}:{kid}".encode()).hexdigest()[:8], 16) % 100
    return "train" if h < 90 else ("validation" if h < 95 else "test")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--bagimsiz-bol", action="store_true")
    ap.add_argument("--baglam-bagimli-cikar", action="store_true")
    ap.add_argument("--yalin-sayi-cikar", action="store_true")
    ap.add_argument("--baglam-ekle", action="store_true",
                    help="bağlam bağımlı talimatlara kaynak dokümanın ilk N karakterini ekler; cevap kesitte "
                         "desteklenmiyorsa örnek elenir")
    ap.add_argument("--baglam-karakter", type=int, default=3000)
    ap.add_argument("--baglam-karakter-ozet", type=int, default=6000,
                    help="karar_ozet için eklenecek kesit uzunluğu (karar sonucu/hükmü de görünsün diye daha uzun). "
                         "Önceki 3000 karakterlik kesitle üretilmiş örneklerde kesit onun üst kümesidir, kontrol geçer.")
    ap.add_argument("--destek-esik", type=float, default=0.5,
                    help="cevap kelime-kök kapsama alt sınırı (sayı + kelime kontrolü)")
    ap.add_argument("--destek-esik-uretken", type=float, default=0.25,
                    help="üretken görevler (senaryo_analiz, meta_talimat) için alt sınır; sayı kontrolü yapılmaz")
    ap.add_argument("--elle-kontrol", default=None, nargs="+",
                    help="elle işaretlenmiş kalite CSV'si (ör. reports/instruction_kalite_ornek.csv)")
    ap.add_argument("--dogrulayan", default="elle_kontrol", help="verified_by alanına yazılacak ad")
    ap.add_argument("--kaynak-dogrula", default=[], nargs="*",
                    help="bu görev türlerinde bağlam eklenmeyen örneklerin cevabı da kaynak kesite karşı doğrulanır "
                         "(sayı + kök kapsama, --destek-esik); desteklenmeyen elenir: kaynak_destek_dusuk / kaynak_sayi_yok")
    ap.add_argument("--tokenizer", default=None, help="isteğe bağlı: token istatistiği için HF tokenizer adı")
    a = ap.parse_args()

    cfg = load_config()
    root = Path(__file__).resolve().parent.parent
    final, rep, ins = root / cfg["paths"]["final"], root / cfg["paths"]["reports"], root / "data" / "instruction"
    (ins / "removed").mkdir(parents=True, exist_ok=True)

    # corpus: doküman -> split
    corpus_split, corpus_parca = {}, defaultdict(list)
    for split in ("train", "validation", "test"):
        f = final / f"{split}.jsonl"
        if f.exists():
            for l in open(f, encoding="utf-8"):
                if l.strip():
                    r_ = json.loads(l)
                    base = r_["document_id"].split("_chunk")[0]
                    corpus_split[base] = split
                    if a.baglam_ekle:
                        corpus_parca[base].append((chunk_no(r_["document_id"]), r_["text"]))
    corpus_metin = {k: "\n\n".join(t_ for _, t_ in sorted(v)) for k, v in corpus_parca.items()}

    # ham örnekler
    ham = []
    for f in sorted(glob.glob(str(ins / "raw_*.jsonl"))):
        for l in open(f, encoding="utf-8"):
            if l.strip():
                r = json.loads(l)
                r.setdefault("task_type", Path(f).stem[4:])
                r["_dosya"] = Path(f).name
                ham.append(r)

    # ------------------------------------------------------------ elle kontrol sonuçları
    elle_hatali, elle_dogru = set(), set()
    if a.elle_kontrol:
        kontroller = ["talimat_anlasilir", "cevap_karsiliyor", "kaynakla_tutarli", "tur_dogru", "dil_uygun"]
        satirlar = []
        for yol_ in a.elle_kontrol:
            with open(yol_, encoding="utf-8-sig", newline="") as fh:
                satirlar.extend(csv.DictReader(fh))
        for row in satirlar:
            d = [(row.get(k) or "").strip().upper() for k in kontroller]
            if not any(d):
                continue  # incelenmemiş satır
            if "H" in d:
                elle_hatali.add(row["id"])
            elif all(x in ("E", "-") for x in d):
                elle_dogru.add(row["id"])
        print(f"Elle kontrol: {len(elle_dogru)} doğrulanmış, {len(elle_hatali)} hatalı örnek okundu")

    # ------------------------------------------------------------ sert elemeler
    tutulan, elenen, gorulen_id, gorulen_anahtar = [], [], set(), set()
    nedenler = Counter()
    for r in ham:
        ins_, res_ = (r.get("instruction") or "").strip(), (r.get("response") or "").strip()
        m_tl = SAYI_TL_RX.match(res_)
        if m_tl:  # "10.000, TL" -> "10.000 TL" (tutar aynı kalır)
            res_ = f"{m_tl.group(1)} {m_tl.group(2).upper()}"
            r["response"], r["_cevap_duzeltildi"] = res_, True
        kid = r.get("source_document")
        neden = None
        if not ins_ or not res_:
            neden = "bos_alan"
        elif r.get("id") in gorulen_id:
            neden = "id_tekrar"
        elif not kid:
            neden = "kaynak_eksik"
        elif kid not in corpus_split:
            neden = "kaynak_corpusta_yok"
        elif r.get("atif_supheli_v2") is True:
            neden = "atif_supheli"
        elif len(BOZUK_RX.findall(ins_ + res_)) >= 3:
            neden = "bozuk_karakter"
        elif (norm(ins_), kid) in gorulen_anahtar:
            neden = "talimat_kaynak_tekrar"
        elif r.get("id") in elle_hatali:
            neden = "elle_kontrol_hatali"
        if neden is None:
            r["_flags"] = []
            cevap_metne_dayaniyor = (r["task_type"] != "kapsam_disi" and CEVAP_METIN_RX.search(tr_lower(res_)))
            if len(ins_) < BAGLAM_KISA_SINIR and (BAGLAM_RX.search(tr_lower(ins_)) or r["task_type"] == "karar_ozet"
                                                  or cevap_metne_dayaniyor):
                r["_flags"].append("baglam_bagimli")
                if META_RX.search(tr_lower(ins_)):
                    r["_flags"].append("meta_talimat")
            if YALIN_SAYI_RX.match(res_):
                r["_flags"].append("yalin_sayi_cevap")
                if ("baglam_bagimli" not in r["_flags"] and len(ins_) < BAGLAM_KISA_SINIR
                        and (OZEL_RX.search(tr_lower(ins_)) or TUTAR_TARIH_RX.search(res_))):
                    r["_flags"].append("baglam_bagimli")
            elif len(res_) < KISA_CEVAP:
                r["_flags"].append("cok_kisa_cevap")
            if len(res_) > UZUN_CEVAP:
                r["_flags"].append("cok_uzun_cevap")
            if a.baglam_bagimli_cikar and "baglam_bagimli" in r["_flags"]:
                neden = "baglam_bagimli"
            elif a.yalin_sayi_cikar and "yalin_sayi_cevap" in r["_flags"]:
                neden = "yalin_sayi_cevap"
        if neden:
            nedenler[neden] += 1
            r["elenme_nedeni"] = neden
            elenen.append(r)
            continue
        if r.get("id") in elle_dogru:
            r["verified"], r["verified_by"] = True, a.dogrulayan
        gorulen_id.add(r.get("id"))
        gorulen_anahtar.add((norm(ins_), kid))
        tutulan.append(r)

    talimat_sayac = Counter(norm(r["instruction"]) for r in tutulan)
    for r in tutulan:
        if talimat_sayac[norm(r["instruction"])] >= TEKRAR_TALIMAT_SINIR:
            r["_flags"].append("ayni_talimat_tekrar")

    # ------------------------------------------------------------ bağlam ekleme
    baglam_say, baglam_destekler = Counter(), []
    if a.baglam_ekle:
        sablonlar = ["{ctx_baslik}\n\n{ins}", "{ins}\n\n{ctx_baslik}", "Aşağıdaki metne dayanarak yanıtlayın.\n\n{ctx_baslik}\n\n{ins}"]
        kalan = []
        for r in tutulan:
            if "baglam_bagimli" not in r["_flags"]:
                kalan.append(r)
                continue
            kid = r["source_document"]
            metin = corpus_metin.get(kid)
            if not metin:
                r["elenme_nedeni"] = "kaynak_metni_yok"
                elenen.append(r)
                nedenler["kaynak_metni_yok"] += 1
                continue
            limit = a.baglam_karakter_ozet if r["task_type"] == "karar_ozet" else a.baglam_karakter
            ctx = baglam_kes(metin, limit)
            r["_baglam_limit"] = limit
            uretken = r["task_type"] in URETKEN_GOREVLER or "meta_talimat" in r["_flags"]
            sayi_eksik, kapsama = destek(r["response"], ctx, sayi_kontrol=not uretken)
            esik = a.destek_esik_uretken if uretken else a.destek_esik
            if (sayi_eksik or kapsama < esik) and r.get("id") not in elle_dogru:  # elle doğrulanan korunur
                r["elenme_nedeni"] = "baglam_sayi_yok" if sayi_eksik else "baglam_destek_dusuk"
                nedenler[r["elenme_nedeni"]] += 1
                baglam_say[(r["task_type"], "elenen")] += 1
                elenen.append(r)
                continue
            sablon = sablonlar[int(hashlib.sha256(str(r.get("id")).encode()).hexdigest()[:4], 16) % len(sablonlar)]
            if "meta_talimat" in r["_flags"] and sablon.startswith("Aşağıdaki"):
                sablon = sablonlar[1]
            r["_instruction_orijinal"] = r["instruction"].strip()
            r["instruction"] = sablon.format(ctx_baslik=f"Metin:\n{ctx}", ins=r["instruction"].strip())
            r["_baglam_destek"] = round(kapsama, 3)
            baglam_say[(r["task_type"], "eklendi")] += 1
            baglam_destekler.append(kapsama)
            kalan.append(r)
        tutulan = kalan

    # ------------------------------------------------------------ kaynak doğrulama (bağlamsız örnekler)
    # Üretimde modele kaynağın ilk --baglam-karakter karakteri verildi ve cevabın YALNIZCA o metne dayanması
    # istendi. Bağlam eklenmeyen örneklerde de cevabın bu kesitte desteklenip desteklenmediği ölçülür.
    kd_say = Counter()
    if a.kaynak_dogrula:
        kalan = []
        for r in tutulan:
            if r["task_type"] in a.kaynak_dogrula and not r.get("_instruction_orijinal"):
                metin = corpus_metin.get(r["source_document"]) or ""
                sayi_eksik, kapsama = destek(r["response"], baglam_kes(metin, a.baglam_karakter))
                r["_kaynak_destek"] = round(kapsama, 3)
                if (sayi_eksik or kapsama < a.destek_esik) and r.get("id") not in elle_dogru:
                    r["elenme_nedeni"] = "kaynak_sayi_yok" if sayi_eksik else "kaynak_destek_dusuk"
                    nedenler[r["elenme_nedeni"]] += 1
                    kd_say[(r["task_type"], "elenen")] += 1
                    elenen.append(r)
                    continue
                kd_say[(r["task_type"], "gecti")] += 1
            kalan.append(r)
        tutulan = kalan

    # Otomatik destek ölçüsünün elle kontrolle uyumu: elle bakılan her örnek için (elenmiş olsa bile)
    # cevabın kaynak kesitte desteklenme ölçüsü ile "kaynakla_tutarli" işareti yan yana yazılır.
    if a.elle_kontrol:
        ham_id = {r.get("id"): r for r in ham}
        dog_yol = rep / "instruction_destek_dogrulama.csv"
        dog_yol.parent.mkdir(parents=True, exist_ok=True)
        dogrulama_satir = []
        with open(dog_yol, "w", encoding="utf-8-sig", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["id", "task_type", "kaynakla_tutarli_elle", "kok_kapsama_3000", "sayi_eksik", "otomatik_karar"])
            for row in satirlar:
                isaret = (row.get("kaynakla_tutarli") or "").strip().upper()
                hr = ham_id.get(row.get("id"))
                if not isaret or hr is None or hr.get("task_type") == "kapsam_disi":
                    continue
                metin = corpus_metin.get(hr.get("source_document")) or ""
                lim = a.baglam_karakter_ozet if hr.get("task_type") == "karar_ozet" else a.baglam_karakter
                uretken = hr.get("task_type") in URETKEN_GOREVLER
                se, kp = destek(hr.get("response") or "", baglam_kes(metin, lim), sayi_kontrol=not uretken)
                karar = "gecer" if not se and kp >= (a.destek_esik_uretken if uretken else a.destek_esik) else "elenir"
                w.writerow([row["id"], hr.get("task_type"), isaret, round(kp, 3), " ".join(se), karar])
                dogrulama_satir.append((hr.get("task_type"), isaret, karar))
        print(f"Otomatik destek / elle kontrol karşılaştırması: {dog_yol}")

    # ------------------------------------------------------------ split
    kaynak_bolum, geri_donus = {}, 0
    for r in tutulan:
        kid = r["source_document"]
        if kid not in kaynak_bolum:
            if a.bagimsiz_bol:
                kaynak_bolum[kid] = hash_bolum(kid, a.seed)
            elif kid in corpus_split:
                kaynak_bolum[kid] = corpus_split[kid]
            else:
                kaynak_bolum[kid] = hash_bolum(kid, a.seed)
                geri_donus += 1
        r["split"] = kaynak_bolum[kid]

    # ------------------------------------------------------------ çıktı
    tok = None
    if a.tokenizer:
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained(a.tokenizer)

    kayitlar = []
    for r in tutulan:
        o = {
            "id": r.get("id"), "task_type": r["task_type"], "source_document": r["source_document"],
            "split": r["split"], "instruction": r["instruction"].strip(), "response": r["response"].strip(),
            "messages": [{"role": "user", "content": r["instruction"].strip()},
                         {"role": "assistant", "content": r["response"].strip()}],
            "generation_method": r.get("generation_method"), "verified": r.get("verified", False),
            "verified_by": r.get("verified_by"),
            "atif_kontrol": (r.get("atif_kontrol_v2") or {}).get("durum"), "flags": r["_flags"],
        }
        if r.get("source_document_orijinal"):
            o["source_document_orijinal"] = r["source_document_orijinal"]
        if r.get("_instruction_orijinal"):
            o.update(instruction_orijinal=r["_instruction_orijinal"], baglam_eklendi=True,
                     baglam_karakter=r["_baglam_limit"], baglam_destek=r["_baglam_destek"])
        if r.get("_kaynak_destek") is not None:
            o["kaynak_destek"] = r["_kaynak_destek"]
        if r.get("_cevap_duzeltildi"):
            o["cevap_duzeltildi"] = True
        if tok is not None:
            o["token_count"] = len(tok.encode(o["instruction"] + "\n" + o["response"], add_special_tokens=False))
        kayitlar.append(o)

    def yaz(yol, veri):
        with open(yol, "w", encoding="utf-8") as f:
            for v in veri:
                f.write(json.dumps(v, ensure_ascii=False) + "\n")

    yaz(final / "instruction_v1.0.jsonl", kayitlar)
    for s in ("train", "validation", "test"):
        yaz(final / f"instruction_{s}.jsonl", [k for k in kayitlar if k["split"] == s])
    yaz(ins / "removed" / "removed_auto.jsonl",
        [{k: v for k, v in r.items() if not k.startswith("_")} for r in elenen])

    # ------------------------------------------------------------ rapor
    kategoriler = sorted({k["task_type"] for k in kayitlar} | {r["task_type"] for r in elenen})
    tablo = {c: Counter(k["split"] for k in kayitlar if k["task_type"] == c) for c in kategoriler}
    hedef = {}
    hp = ins / "hedef_dagilim.json"
    if hp.exists():
        hedef = json.load(open(hp, encoding="utf-8"))
    toplam = len(kayitlar)
    with open(rep / "instruction_kategori_dagilimi.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["kategori", "train", "validation", "test", "toplam", "yuzde", "hedef", "kalan"])
        for c in kategoriler:
            t = sum(tablo[c].values())
            h = hedef.get(c, "")
            w.writerow([c, tablo[c]["train"], tablo[c]["validation"], tablo[c]["test"], t,
                        f"{100 * t / max(toplam, 1):.1f}", h, (h - t) if isinstance(h, int) else ""])

    L = []
    L.append("# Instruction Dataset v1.0: istatistik raporu\n")
    L.append(f"- Ham örnek: {len(ham)} | elenen: {len(elenen)} | **final: {toplam}**")
    if nedenler:
        L.append("- Elenme nedenleri: " + ", ".join(f"{k}: {v}" for k, v in nedenler.most_common()))
    sp = Counter(k["split"] for k in kayitlar)
    L.append(f"- Split (örnek): train {sp['train']} / validation {sp['validation']} / test {sp['test']}")
    ks = Counter(kaynak_bolum.values())
    L.append(f"- Kaynak doküman: {len(kaynak_bolum)} (train {ks['train']} / validation {ks['validation']} / "
             f"test {ks['test']}); corpus'ta olmadığı için hash ile atananlar: {geri_donus}")
    for s in ("validation", "test"):
        if toplam and sp[s] / toplam < 0.03:
            L.append(f"- UYARI: {s} kümesi örneklerin %{100 * sp[s] / toplam:.1f}'i, çok küçük. "
                     f"--bagimsiz-bol veya daha fazla kaynak dokümanı düşünün.")

    L.append("\n## Kategori dağılımı\n")
    L.append("| Kategori | Train | Val | Test | Toplam | % | Hedef | Kalan |\n|---|---|---|---|---|---|---|---|")
    for c in kategoriler:
        t = sum(tablo[c].values())
        h = hedef.get(c, "")
        L.append(f"| {c} | {tablo[c]['train']} | {tablo[c]['validation']} | {tablo[c]['test']} | {t} | "
                 f"{100 * t / max(toplam, 1):.1f} | {h} | {(h - t) if isinstance(h, int) else ''} |")
    if kategoriler and toplam:
        en_buyuk = max(sum(tablo[c].values()) for c in kategoriler)
        L.append(f"\nEn büyük kategori toplamın %{100 * en_buyuk / toplam:.1f}'i.")

    L.append("\n## Otomatik bayraklar (kategoriye göre örnek sayısı)\n")
    bayrak = defaultdict(Counter)
    for k in kayitlar:
        for f_ in k["flags"]:
            bayrak[f_][k["task_type"]] += 1
    if not bayrak:
        L.append("Bayraklı örnek yok.")
    for f_, c in sorted(bayrak.items()):
        L.append(f"- **{f_}**: {sum(c.values())} ({', '.join(f'{k}: {v}' for k, v in c.most_common())})")

    if a.baglam_ekle:
        L.append("\n## Bağlam ekleme (--baglam-ekle)\n")
        L.append(f"- Bağlam bağımlı örneğe kaynak dokümanın ilk {a.baglam_karakter} karakteri eklendi; "
                 f"cevap kesitte desteklenmeyenler elendi (kök kapsama < {a.destek_esik}, üretken görevlerde < "
                 f"{a.destek_esik_uretken}; sayılı cevaplarda sayı kesitte yoksa).")
        for c in kategoriler:
            e, x = baglam_say[(c, "eklendi")], baglam_say[(c, "elenen")]
            if e or x:
                L.append(f"- {c}: eklenen {e}, elenen {x}")
        if baglam_destekler:
            L.append(f"- Eklenenlerde kök kapsama medyanı: {statistics.median(baglam_destekler):.2f}")

    if a.kaynak_dogrula:
        L.append("\n## Kaynak doğrulama (--kaynak-dogrula, bağlam eklenmeyen örnekler)\n")
        L.append(f"- Cevap, üretimde modele verilen kaynak kesitine (ilk {a.baglam_karakter} karakter) karşı ölçüldü; "
                 f"cevaptaki 2+ haneli sayı kesitte yoksa ya da kök kapsama < {a.destek_esik} ise elendi.")
        for c in a.kaynak_dogrula:
            L.append(f"- {c}: geçen {kd_say[(c, 'gecti')]}, elenen {kd_say[(c, 'elenen')]}")
    if a.elle_kontrol and dogrulama_satir:
        L.append("\n## Otomatik kaynak desteği ile elle kontrolün karşılaştırması\n")
        L.append("Elle bakılan örneklerde (kapsam_disi hariç) `kaynakla_tutarli` işareti ile otomatik ölçünün kararı "
                 "(`reports/instruction_destek_dogrulama.csv`):\n")
        L.append("| Elle \\ Otomatik | geçer | elenir |\n|---|---|---|")
        for isr in ("E", "H"):
            L.append(f"| {isr} | {sum(1 for _, i, k in dogrulama_satir if i == isr and k == 'gecer')} | "
                     f"{sum(1 for _, i, k in dogrulama_satir if i == isr and k == 'elenir')} |")
        for c in sorted({t for t, _, _ in dogrulama_satir}):
            g = [(i, k) for t, i, k in dogrulama_satir if t == c]
            L.append(f"- {c}: E→geçer {sum(1 for i, k in g if i == 'E' and k == 'gecer')}, "
                     f"E→elenir {sum(1 for i, k in g if i == 'E' and k == 'elenir')}, "
                     f"H→geçer {sum(1 for i, k in g if i == 'H' and k == 'gecer')}, "
                     f"H→elenir {sum(1 for i, k in g if i == 'H' and k == 'elenir')}")

    L.append("\n## Uzunluk (karakter; medyan / p95 / maks)\n")
    L.append("| Kategori | Talimat | Cevap |" + (" Token (medyan / p95) |" if tok else "") + "\n|---|---|---|" + ("---|" if tok else ""))
    for c in kategoriler:
        ks_ = [k for k in kayitlar if k["task_type"] == c]
        if not ks_:
            continue
        li, lr = [len(k["instruction"]) for k in ks_], [len(k["response"]) for k in ks_]
        satir = (f"| {c} | {int(statistics.median(li))} / {yuzdelik(li, 95)} / {max(li)} | "
                 f"{int(statistics.median(lr))} / {yuzdelik(lr, 95)} / {max(lr)} |")
        if tok:
            tk = [k["token_count"] for k in ks_]
            satir += f" {int(statistics.median(tk))} / {yuzdelik(tk, 95)} |"
        L.append(satir)

    L.append("\n## Cevap şablonu çeşitliliği (her kategoride en sık 5 başlangıç: ilk 6 kelime)\n")
    for c in kategoriler:
        ks_ = [k for k in kayitlar if k["task_type"] == c]
        if len(ks_) < 5:
            continue
        acilis = Counter(" ".join(k["response"].split()[:6]) for k in ks_)
        en = acilis.most_common(3)
        oran = 100 * en[0][1] / len(ks_)
        L.append(f"- **{c}** ({len(ks_)} örnek, en sık açılış %{oran:.0f}): " +
                 " | ".join(f"“{x}” x{n}" for x, n in en))

    L.append("\n## En sık tekrar eden talimatlar\n")
    for t, n in talimat_sayac.most_common(8):
        if n >= 3:
            L.append(f"- x{n}: “{t[:90]}”")

    L.append("\n## Kaynak dokümana göre örnek sayısı\n")
    per = Counter(k["source_document"] for k in kayitlar)
    L.append(f"- Doküman başına örnek: medyan {int(statistics.median(per.values())) if per else 0}, "
             f"maks {max(per.values()) if per else 0}")
    L.append("- En çok örnek üreten 5 doküman: " + ", ".join(f"{d} ({n})" for d, n in per.most_common(5)))
    L.append("- Kaynak türüne göre örnek: " + ", ".join(
        f"{t}: {n}" for t, n in Counter(k["source_document"].split(":")[0] for k in kayitlar).most_common()))

    L.append("\n## Üretim yöntemi ve doğrulama\n")
    for g, n in Counter(k["generation_method"] for k in kayitlar).most_common():
        L.append(f"- {g}: {n}")
    L.append(f"- Elle doğrulanmış (verified=true): {sum(1 for k in kayitlar if k['verified'])}")
    L.append("- Atıf kontrolü durumu: " + ", ".join(f"{d}: {n}" for d, n in Counter(k['atif_kontrol'] for k in kayitlar).most_common()))
    (rep / "instruction_istatistik.md").write_text("\n".join(L) + "\n", encoding="utf-8")

    print(f"Ham: {len(ham)} | elenen: {len(elenen)} {dict(nedenler)} | final: {toplam}")
    print(f"Split: train {sp['train']} / validation {sp['validation']} / test {sp['test']}")
    for f_, c in sorted(bayrak.items()):
        print(f"  bayrak {f_}: {sum(c.values())}  ({dict(c)})")
    print("Dosyalar: data/final/instruction_v1.0.jsonl (+ _train/_validation/_test), "
          "data/instruction/removed/removed_auto.jsonl")
    print("Rapor: reports/instruction_istatistik.md, reports/instruction_kategori_dagilimi.csv")


if __name__ == "__main__":
    main()