#!/usr/bin/env python
"""21_check_clean_rules.py - 03_clean.py'deki üç riskli kuralın GERÇEK veride ne kadar bilgi sildiğini ölçer.

SALT-OKUNUR: hiçbir veri dosyasını değiştirmez, sadece reports/clean_rules_check.txt yazar.

Ölçülen kurallar (kalıplar 03_clean.py ile birebir aynıdır):
  A) Mahkeme kuralı: satırı "Yargıtay" ile başlayan HER satırı siler (^...Y A R G I T A Y.*$).
     Gövde metnindeki "Yargıtay ... kararında ..." diye başlayan paragraf da silinmiş olabilir.
  B) TBMM kuralı: Başkan/Başkanvekili/Sözcü/Kâtip/Üye kelimelerini metnin HER yerinden siler.
     İmza satırı dışında, cümle içinde geçenler de silinir.
  C) Kısa satır kuralı: <20 karakterli, noktalamasız satırı siler. Mevzuatta "MADDE n"
     satırından hemen önce gelen madde başlıkları (Yürürlük, Bilgilendirme...) bu yüzden gider.

NOT: A-C bölümleri ESKİ kuralların extracted metindeki etkisini ölçer (düzeltmeden önceki
durumu gösterir). 03_clean.py düzeltildikten ve yeniden çalıştırıldıktan sonra E bölümü,
data/cleaned üzerinde düzeltmelerin tuttuğunu doğrular.

Kullanım:  python scripts/21_check_clean_rules.py
"""
import importlib.util
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from common import load_config  # noqa: E402

spec = importlib.util.spec_from_file_location("clean03", HERE / "03_clean.py")
clean03 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(clean03)

# 03_clean.py::_mahkeme_ozel_temizlik içindeki kalıpla aynı
YARGITAY_SATIR_RX = re.compile(r'^[T\.\sC\.]*\s*Y\s*A\s*R\s*G\s*I\s*T\s*A\s*Y.*$', re.MULTILINE | re.IGNORECASE)
# 03_clean.py::_tbmm_ozel_temizlik içindeki kalıpla aynı
UNVAN_RX = re.compile(r'\b(Başkan|Başkanvekili|Sözcü|Kâtip|Üye)\b')
UNVANLAR = {"Başkan", "Başkanvekili", "Sözcü", "Kâtip", "Üye"}
MADDE_RX = re.compile(r"^(GEÇİCİ\s+|EK\s+)?MADDE\s+\d+", re.IGNORECASE)

cikti = []


def p(s=""):
    print(s)
    cikti.append(s)


def kisalt(s, n=170):
    s = " ".join(s.split())
    return s if len(s) <= n else s[:n] + "..."


def main():
    cfg = load_config()
    root = HERE.parent
    ext = root / cfg["paths"]["extracted"]
    rep = root / cfg["paths"]["reports"]
    rep.mkdir(parents=True, exist_ok=True)

    # ---------------------------------------------------------------- A) Yargıtay satır kuralı
    p("=" * 70)
    p("A) 'Yargıtay' ile başlayan satırların silinmesi (mahkeme kuralı)")
    p("=" * 70)
    kaynaklar = [("yargitay", ext / "yargitay_extracted.jsonl")]
    for ad in ("aym", "higm"):
        for t in sorted((ext / ad).glob("*.txt")) if (ext / ad).exists() else []:
            kaynaklar.append((f"{ad}:{t.stem}", t))

    toplam_eslesme = paragraf_boyutlu = silinen_kar = toplam_kar = etkilenen_dok = 0
    ornekler = []
    kisa_sayac = Counter()
    for etiket, yol_ in kaynaklar:
        if not yol_.exists():
            continue
        if yol_.suffix == ".jsonl":
            metinler = (json.loads(l).get("text", "") for l in open(yol_, encoding="utf-8") if l.strip())
        else:
            metinler = [yol_.read_text(encoding="utf-8")]
        for metin in metinler:
            toplam_kar += len(metin)
            bu_dok = 0
            for m in YARGITAY_SATIR_RX.finditer(metin):
                s = m.group(0).strip()
                if not s:
                    continue
                toplam_eslesme += 1
                silinen_kar += len(s)
                # başlık kalıntısı: harf aralıklı veya kısa. Paragraf boyutlu satırlar şüpheli.
                if len(s) < 80:
                    kisa_sayac[" ".join(s.split())[:80]] += 1
                if len(s) >= 80:
                    paragraf_boyutlu += 1
                    bu_dok += 1
                    ornekler.append((len(s), etiket, s))
            etkilenen_dok += 1 if bu_dok else 0
    p(f"Kuralın sildiği satır: {toplam_eslesme}  (toplam {silinen_kar:,} karakter, "
      f"metnin %{100 * silinen_kar / max(toplam_kar, 1):.3f}'i)")
    p(f"Bunlardan 80+ karakterlik, paragraf boyutlu olanlar: {paragraf_boyutlu} ({etkilenen_dok} dokümanda)")
    for uz, et, s in sorted(ornekler, reverse=True)[:8]:
        p(f"  [{et}] ({uz} kar.) {kisalt(s)}")
    if not ornekler:
        p("  -> paragraf boyutlu silinen satır yok: kural güvenli görünüyor.")
    p("En sık silinen KISA satırlar (başlık kalıntıları; asıl hedef bunlardı):")
    for k, v in kisa_sayac.most_common(12):
        p(f"  x{v}: {k}")

    # ---------------------------------------------------------------- B) TBMM unvan kelimeleri
    p()
    p("=" * 70)
    p("B) TBMM: Başkan/Başkanvekili/Sözcü/Kâtip/Üye kelimelerinin her yerden silinmesi")
    p("=" * 70)
    imza = cumle_ici = 0
    ornek_b = []
    for t in sorted((ext / "tbmm").glob("*.txt")) if (ext / "tbmm").exists() else []:
        metin = t.read_text(encoding="utf-8")
        for m in UNVAN_RX.finditer(metin):
            bas = metin.rfind("\n", 0, m.start()) + 1
            son = metin.find("\n", m.end())
            satir = metin[bas: son if son != -1 else len(metin)]
            if all(k in UNVANLAR for k in satir.split()):
                imza += 1
            else:
                cumle_ici += 1
                ornek_b.append(f"[{t.stem}] ...{metin[max(0, m.start() - 45): m.end() + 45]}...")
    p(f"İmza satırı (silinmesi doğru): {imza}")
    p(f"Cümle içinde geçen (silinmesi bilgi kaybı): {cumle_ici}")
    for s in ornek_b[:8]:
        p("  " + " ".join(s.split()))

    # ---------------------------------------------------------------- C) mevzuat madde başlıkları
    p()
    p("=" * 70)
    p("C) Mevzuat: 'MADDE n' satırından hemen önce gelen kısa madde başlıklarının silinmesi")
    p("=" * 70)
    basliklar, dok_say = Counter(), Counter()
    for t in sorted((ext / "mevzuat").glob("*.txt")) if (ext / "mevzuat").exists() else []:
        satirlar = t.read_text(encoding="utf-8").replace("\n\f\n", "\n\n").split("\n")
        for i, s in enumerate(satirlar):
            g = s.strip()
            if not (0 < len(g) < clean03.SATIR_ESIGI) or re.search(r"[.,;:]", g) or clean03.YAPI_BASLIGI_RX.match(g):
                continue
            sonraki = next((x.strip() for x in satirlar[i + 1:] if x.strip()), "")
            if MADDE_RX.match(sonraki):
                basliklar[g] += 1
                dok_say[t.stem] += 1
    p(f"Silinen madde başlığı: {sum(basliklar.values())} ({len(dok_say)} dokümanda)")
    p("En sık silinenler: " + ", ".join(f"{k} (x{v})" for k, v in basliklar.most_common(12)))
    p("Doküman bazında: " + ", ".join(f"{k}:{v}" for k, v in dok_say.most_common(8)))

    # ---------------------------------------------------------------- D) bozuk kodlama
    p()
    p("=" * 70)
    p("D) Bozuk kodlama taraması (final corpus): Türkçede olmayan ð þ ý Ý Þ Ð harfleri")
    p("=" * 70)
    rx = re.compile("[ðþýÝÞÐ]")
    final = root / cfg["paths"]["final"]
    etkilenen, kaynak_say = [], Counter()
    for split in ("train", "validation", "test"):
        f = final / f"{split}.jsonl"
        if not f.exists():
            continue
        for l in open(f, encoding="utf-8"):
            if not l.strip():
                continue
            r = json.loads(l)
            n = len(rx.findall(r.get("text", "")))
            if n >= 5:
                etkilenen.append((n, split, r.get("document_id"), r.get("source")))
                kaynak_say[r.get("source")] += 1
    p(f"5+ şüpheli karakter içeren kayıt: {len(etkilenen)}  kaynaklara göre: {dict(kaynak_say)}")
    for n, split, did, src in sorted(etkilenen, reverse=True)[:12]:
        p(f"  {n:5d}  [{split}] {did} ({src})")

    # ---------------------------------------------------------------- E) düzeltme doğrulaması
    p()
    p("=" * 70)
    p("E) Düzeltme doğrulaması (data/cleaned üzerinde)")
    p("=" * 70)
    cln = root / cfg["paths"]["cleaned"]
    yc = cln / "yargitay_cleaned.jsonl"
    if yc.exists():
        baslik_rx = re.compile(r'^[T\.\sC\.]*\s*Y\s*A\s*R\s*G\s*I\s*T\s*A\s*Y', re.MULTILINE)
        kalan_baslik = alinti = 0
        for l in open(yc, encoding="utf-8"):
            if l.strip():
                t = json.loads(l).get("text", "")
                kalan_baslik += len(baslik_rx.findall(t))
                alinti += sum(1 for x in t.split("\n") if x.startswith("Yargıtay ") and len(x) >= 80)
        p(f"Yargıtay: kalan BÜYÜK harfli başlık satırı = {kalan_baslik} (beklenen: ~0)")
        p(f"Yargıtay: 'Yargıtay ...' ile başlayan 80+ karakterlik paragraf = {alinti} (beklenen: 80+, eskiden 0)")
    mevz = cln / "mevzuat"
    if mevz.exists():
        genel = {"Tanımlar", "Yürürlük", "Amaç", "Kapsam", "Yürütme", "Dayanak"}
        say = sum(1 for t in mevz.glob("*.txt") for x in t.read_text(encoding="utf-8").split("\n") if x.strip() in genel)
        p(f"Mevzuat: genel madde başlığı satırı (Tanımlar, Yürürlük...) = {say} (beklenen: ~190, eskiden 0)")
    tb = cln / "tbmm"
    if tb.exists():
        rxb = re.compile("[ðÐýÝþÞ]")
        bozuk = sum(len(rxb.findall(t.read_text(encoding="utf-8"))) for t in tb.glob("*.txt"))
        cum = sum(t.read_text(encoding="utf-8").count("Başkan dâhil") for t in tb.glob("*.txt"))
        p(f"TBMM: bozuk kodlama harfi = {bozuk} (beklenen: 0); 'Başkan dâhil' ifadesi = {cum} (beklenen: 1+)")

    (rep / "clean_rules_check.txt").write_text("\n".join(cikti), encoding="utf-8")
    p("\nRapor: reports/clean_rules_check.txt")


if __name__ == "__main__":
    main()