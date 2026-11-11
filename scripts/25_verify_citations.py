#!/usr/bin/env python
"""25_verify_citations.py - instruction cevaplarındaki alıntı ve atıfları kaynak metne karşı doğrular.
(Eski 12_verify_citations.py'nin yerine geçer.)

Her örneğin `response` alanında şunlar aranır ve source_document'ın FINAL CORPUS metninde (tüm
chunk'ları birleştirilmiş) kontrol edilir:
  1) Alıntılar   : “...”, "..." ve «...» içindeki metin (en az 5 kelime). Noktalama, büyük/küçük harf ve
                   boşluk farkları yok sayılır. "..." / "…" ile bölünmüş alıntıların her parçası ayrı
                   kontrol edilir. Birebir bulunamazsa 4-kelimelik parçaların %85'i metinde varsa
                   "yaklaşık" sayılır (kabul edilir ama raporlanır).
  2) Esas/karar numaraları : 2014/14920 gibi (yıl/sıra). Kaynakta geçmiyorsa şüpheli.
  3) Madde numaraları      : "8. madde", "58 inci maddesi", "madde 11" gibi. Kaynakta o sayının yakınında
                   "madde" kelimesi geçmiyorsa şüpheli.
Kaynak corpus'ta yoksa durum "kaynak_yok". 24_remap... ile eşlenen örneklerde (source_document_orijinal
dolu) bulunamayan öğeler elenen orijinal kararda (data/filtered) bulunuyorsa durum
"yalniz_orijinalde" olur: öğe orijinal kararda var, corpus'taki temsilcide yok.

Varsayılan DRY-RUN: yalnızca reports/instruction_atif_dogrulama.csv yazar. --apply: her kayda
`atif_kontrol_v2` (ayrıntı) ve `atif_supheli_v2` (bool) ekler; eski `atif_supheli` alanına
DOKUNMAZ (elle verilmiş kararlar kaybolmasın). Yedek: data/instruction/_backup_before_verify/.

Kullanım:
  python scripts/25_verify_citations.py
  python scripts/25_verify_citations.py --apply
"""
import argparse
import csv
import glob
import json
import re
import shutil
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import load_config  # noqa: E402

MIN_KELIME = 5
RESP_ALANLARI = ["response", "cevap", "output", "answer", "yanit"]
QUOTE_RX = [
    re.compile(r"“([^”]{10,}?)”"),
    re.compile(r"«([^»]{10,}?)»"),
    re.compile(r'"([^"\n]{10,}?)"'),
]
ELIPS_RX = re.compile(r"\s*(?:\.{2,}|…|\[\s*\.{2,}\s*\]|\(\s*\.{2,}\s*\))\s*")
ESAS_RX = re.compile(r"\b(\d{4})\s*/\s*(\d{1,6})\b")
MADDE_RX = [
    re.compile(r"\b(\d{1,3})\s*(?:\.|[’']?(?:inci|ıncı|nci|ncı|uncu|üncü|ncü))\s*madde", re.IGNORECASE),
    re.compile(r"\bmadde\s*(\d{1,3})\b", re.IGNORECASE),
]


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s)
    s = s.replace("İ", "i").replace("I", "ı").lower()
    s = re.sub(r"[\W_]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def shingles(words, k=4):
    return {" ".join(words[i:i + k]) for i in range(max(0, len(words) - k + 1))}


def cevap_al(r):
    for a in RESP_ALANLARI:
        if isinstance(r.get(a), str):
            return r[a]
    for m in reversed(r.get("messages") or []):
        if m.get("role") == "assistant":
            return m.get("content", "")
    return None


class Kaynak:
    """Doküman metnini (chunk'lar birleştirilmiş, normalize) ve gerektiğinde shingle'ını önbellekler."""

    def __init__(self, metinler):
        self.metinler = metinler
        self._n, self._sh = {}, {}

    def var(self, kid):
        return kid in self.metinler

    def norm(self, kid):
        if kid not in self._n:
            self._n[kid] = norm(self.metinler[kid])
        return self._n[kid]

    def sh(self, kid):
        if kid not in self._sh:
            self._sh[kid] = shingles(self.norm(kid).split())
        return self._sh[kid]


def alinti_kontrol(cevap, kaynak, kid, esik):
    """Dönüş: (toplam, birebir, yaklasik, bulunamayan[list])."""
    toplam = birebir = yaklasik = 0
    bulunamayan = []
    src = kaynak.norm(kid)
    for rx in QUOTE_RX:
        for m in rx.finditer(cevap):
            for parca in ELIPS_RX.split(m.group(1)):
                n = norm(parca)
                w = n.split()
                if len(w) < MIN_KELIME:
                    continue
                toplam += 1
                if n in src:
                    birebir += 1
                    continue
                sq = shingles(w)
                oran = len(sq & kaynak.sh(kid)) / len(sq) if sq else 0
                if oran >= esik:
                    yaklasik += 1
                else:
                    bulunamayan.append(parca.strip())
    return toplam, birebir, yaklasik, bulunamayan


def esas_kontrol(cevap, kaynak, kid):
    src = kaynak.norm(kid)
    bul = []
    for y, n in set(ESAS_RX.findall(cevap)):
        if f"{y} {n}" not in src:
            bul.append(f"{y}/{n}")
    return bul


def madde_kontrol(cevap, kaynak, kid):
    src = kaynak.norm(kid)
    sayilar = {int(x) for rx in MADDE_RX for x in rx.findall(cevap)}
    bul = []
    for n in sorted(sayilar):
        ok = False
        for i, m in enumerate(re.finditer(rf"\b{n}\b", src)):
            if i > 2000:
                break
            if "madde" in src[max(0, m.start() - 50): m.end() + 50]:
                ok = True
                break
        if not ok:
            bul.append(f"madde {n}")
    return bul


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--yaklasik-esik", type=float, default=0.85)
    a = ap.parse_args()

    cfg = load_config()
    root = Path(__file__).resolve().parent.parent
    final, rep = root / cfg["paths"]["final"], root / cfg["paths"]["reports"]
    ins = root / "data" / "instruction"

    # corpus metinleri: base id -> chunk'lar birleşik
    parcalar = defaultdict(list)
    for split in ("train", "validation", "test"):
        f = final / f"{split}.jsonl"
        if f.exists():
            for l in open(f, encoding="utf-8"):
                if l.strip():
                    r = json.loads(l)
                    parcalar[r["document_id"].split("_chunk")[0]].append((r["document_id"], r["text"]))
    metinler = {k: "\n\n".join(t for _, t in sorted(v)) for k, v in parcalar.items()}
    corpus = Kaynak(metinler)

    # orijinal (elenen) kararlar: yalnızca eşlenmiş örnekler için gerekir
    dosyalar = sorted(glob.glob(str(ins / "raw_*.jsonl")))
    gerekli = set()
    for f in dosyalar:
        for l in open(f, encoding="utf-8"):
            if l.strip():
                o = json.loads(l).get("source_document_orijinal")
                if o:
                    gerekli.add(o)
    orijinal_metin = {}
    filt = root / "data" / "filtered" / "yargitay_filtered.jsonl"
    if gerekli and filt.exists():
        for l in open(filt, encoding="utf-8"):
            if l.strip():
                r = json.loads(l)
                if r["document_id"] in gerekli:
                    orijinal_metin[r["document_id"]] = r["text"]
    orijinal = Kaynak(orijinal_metin)

    sayac, tur_say, dosya_say = Counter(), Counter(), defaultdict(Counter)
    rapor, yeni_icerik = [], {}
    for f in dosyalar:
        ad = Path(f).stem
        satirlar = []
        for l in open(f, encoding="utf-8"):
            if not l.strip():
                satirlar.append(l)
                continue
            r = json.loads(l)
            kid = r.get("source_document")
            cevap = cevap_al(r)
            if cevap is None:
                print(f"UYARI: {ad} içinde cevap alanı bulunamadı. Alanlar: {list(r)}")
                sys.exit(1)

            ayrinti = {"alinti": 0, "alinti_bulunamayan": 0, "esas_karar_bulunamayan": 0, "madde_bulunamayan": 0}
            kalemler = []
            if not corpus.var(kid):
                durum, supheli = "kaynak_yok", True
            else:
                top, bi, ya, bul_a = alinti_kontrol(cevap, corpus, kid, a.yaklasik_esik)
                bul_e = esas_kontrol(cevap, corpus, kid)
                bul_m = madde_kontrol(cevap, corpus, kid)
                ayrinti.update(alinti=top, alinti_yaklasik=ya,
                               alinti_bulunamayan=len(bul_a), esas_karar_bulunamayan=len(bul_e),
                               madde_bulunamayan=len(bul_m))
                kalemler = bul_a + bul_e + bul_m
                if kalemler:
                    o_id = r.get("source_document_orijinal")
                    if o_id and orijinal.var(o_id):
                        _, _, _, oa = alinti_kontrol(cevap, orijinal, o_id, a.yaklasik_esik)
                        oe, om = esas_kontrol(cevap, orijinal, o_id), madde_kontrol(cevap, orijinal, o_id)
                        if len(oa) + len(oe) + len(om) < len(kalemler):
                            ayrinti["orijinalde_bulunan"] = len(kalemler) - (len(oa) + len(oe) + len(om))
                            durum = "yalniz_orijinalde" if not (oa or oe or om) else "supheli"
                        else:
                            durum = "supheli"
                    else:
                        durum = "supheli"
                    supheli = True
                elif top + len(ESAS_RX.findall(cevap)) + len(MADDE_RX[1].findall(cevap)) == 0:
                    durum, supheli = "alinti_yok", False
                else:
                    durum, supheli = "dogrulandi", False

            sayac[durum] += 1
            dosya_say[ad][durum] += 1
            for k in ("alinti_bulunamayan", "esas_karar_bulunamayan", "madde_bulunamayan"):
                tur_say[k] += 1 if ayrinti.get(k) else 0
            if supheli:
                rapor.append([ad, r.get("id"), kid, r.get("source_document_orijinal", ""), durum,
                              ayrinti["alinti"], ayrinti["alinti_bulunamayan"], ayrinti["esas_karar_bulunamayan"],
                              ayrinti["madde_bulunamayan"], " | ".join(x[:80] for x in kalemler[:3]),
                              cevap[:150].replace("\n", " ")])
            if a.apply:
                r["atif_kontrol_v2"] = dict(durum=durum, **ayrinti)
                r["atif_supheli_v2"] = supheli
                l = json.dumps(r, ensure_ascii=False) + "\n"
            satirlar.append(l if l.endswith("\n") else l + "\n")
        yeni_icerik[f] = satirlar

    with open(rep / "instruction_atif_dogrulama.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["dosya", "id", "source_document", "source_document_orijinal", "durum", "alinti_toplam",
                    "alinti_bulunamayan", "esas_karar_bulunamayan", "madde_bulunamayan", "ornekler",
                    "cevap_ilk_150"])
        w.writerows(rapor)

    toplam = sum(sayac.values())
    print(f"Toplam örnek: {toplam}")
    for d, n in sayac.most_common():
        print(f"  {d}: {n} (%{100 * n / toplam:.1f})")
    print(f"Şüpheli örneklerde sorun türleri (örnek sayısı): {dict(tur_say)}")
    print("Dosya bazında şüpheli (supheli+kaynak_yok+yalniz_orijinalde / toplam):")
    for ad, c in sorted(dosya_say.items()):
        s = c["supheli"] + c["kaynak_yok"] + c["yalniz_orijinalde"]
        print(f"  {ad}: {s} / {sum(c.values())}")
    print("Rapor: reports/instruction_atif_dogrulama.csv")

    if not a.apply:
        print("\nDRY-RUN: instruction dosyaları değişmedi. Uygulamak için --apply ekleyin.")
        return
    yedek = ins / "_backup_before_verify"
    yedek.mkdir(exist_ok=True)
    for f, satirlar in yeni_icerik.items():
        hedef = yedek / Path(f).name
        if not hedef.exists():
            shutil.copy2(f, hedef)
        with open(f, "w", encoding="utf-8", newline="") as fo:
            fo.writelines(satirlar)
    print(f"\nUYGULANDI. Orijinaller: {yedek}")


if __name__ == "__main__":
    main()