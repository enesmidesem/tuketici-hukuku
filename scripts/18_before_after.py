#!/usr/bin/env python
"""18_before_after.py - temizliğin etkisini gösteren öncesi/sonrası örnek raporu.

Rehber (Hafta 4) en az 10-20 örnekte metnin öncesini ve sonrasını karşılaştırmalı
kaydetmeyi ister. Bu script data/extracted ile data/cleaned'ı karşılaştırır:
  - boyut ve azalma yüzdesi
  - temiz metinde bire bir bulunamayan satırlar (header/footer, sayfa no vb.)
  - aynı bölgeden ÖNCE / SONRA kesitleri
Çıktı: reports/cleaning_before_after.md  (sunum için doğrudan kullanılabilir)

Kullanım:  python scripts/18_before_after.py [--seed 42]
"""
import argparse
import json
import random
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import load_config  # noqa: E402

DAGILIM = {"mevzuat": 4, "aym": 3, "higm": 2, "tbmm": 2}  # + yargitay_n
KESIT = 600


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", s)).strip()


def kaldirilan_satirlar(ham: str, temiz: str):
    temiz_n = norm(temiz)
    sayac = Counter()
    for satir in ham.splitlines():
        s = norm(satir)
        if len(s) < 3:
            continue
        if s not in temiz_n:
            sayac[s[:100]] += 1
    return sayac


def kesitler(ham: str, temiz: str):
    sayfalar = ham.split("\f")
    sayfa = sayfalar[1] if len(sayfalar) > 1 else sayfalar[0]
    oncesi = sayfa.strip()[:KESIT]
    for satir in sayfa.splitlines()[:12]:
        s = satir.strip()
        if len(s) >= 40:
            poz = temiz.find(s[:40])
            if poz >= 0:
                return oncesi, temiz[poz:poz + KESIT]
    return ham.strip()[:KESIT], temiz.strip()[:KESIT]


def blok(f, kimlik, ham, temiz):
    azalma = 100 * (1 - len(temiz) / max(len(ham), 1))
    f.write(f"## {kimlik}\n\n")
    f.write(f"- ham: {len(ham):,} karakter | temiz: {len(temiz):,} karakter | azalma: %{azalma:.1f}\n")
    kal = kaldirilan_satirlar(ham, temiz)
    f.write(f"- temiz metinde bire bir bulunamayan satır: {sum(kal.values())} "
            f"({len(kal)} farklı) -- header/footer, sayfa no veya birleştirilen satırlar\n\n")
    if kal:
        f.write("En sık geçenler:\n\n")
        for s, n in kal.most_common(10):
            f.write(f"- `{s}` x{n}\n")
        f.write("\n")
    once, sonra = kesitler(ham, temiz)
    f.write("**ÖNCE**\n\n```\n" + once + "\n```\n\n**SONRA**\n\n```\n" + sonra + "\n```\n\n---\n\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--yargitay-n", type=int, default=3)
    a = ap.parse_args()

    cfg = load_config()
    root = Path(__file__).resolve().parent.parent
    ext, cln = root / cfg["paths"]["extracted"], root / cfg["paths"]["cleaned"]
    rep = root / cfg["paths"]["reports"]
    rep.mkdir(parents=True, exist_ok=True)
    rnd = random.Random(a.seed)
    toplam = 0

    with open(rep / "cleaning_before_after.md", "w", encoding="utf-8") as f:
        f.write("# Temizlik öncesi / sonrası örnekleri\n\n"
                f"Rastgele örnekleme, seed={a.seed}. Kaynak: data/extracted -> data/cleaned.\n\n")
        for kaynak, n in DAGILIM.items():
            adlar = sorted(p.name for p in (cln / kaynak).glob("*.txt") if (ext / kaynak / p.name).exists())
            for ad in rnd.sample(adlar, min(n, len(adlar))):
                ham = (ext / kaynak / ad).read_text(encoding="utf-8")
                temiz = (cln / kaynak / ad).read_text(encoding="utf-8")
                blok(f, f"{kaynak}:{ad[:-4]}", ham, temiz)
                toplam += 1

        yc, ye = cln / "yargitay_cleaned.jsonl", ext / "yargitay_extracted.jsonl"
        if yc.exists() and ye.exists():
            ham_map = {}
            with open(ye, encoding="utf-8") as fh:
                for l in fh:
                    if l.strip():
                        r = json.loads(l)
                        ham_map[r["document_id"]] = r.get("text", "")
            temiz_list = []
            with open(yc, encoding="utf-8") as fh:
                for l in fh:
                    if l.strip():
                        r = json.loads(l)
                        if r["document_id"] in ham_map:
                            temiz_list.append(r)
            for r in rnd.sample(temiz_list, min(a.yargitay_n, len(temiz_list))):
                blok(f, f"yargitay:{r['document_id']}", ham_map[r["document_id"]], r.get("text", ""))
                toplam += 1
    print(f"{toplam} örnek yazıldı -> reports/cleaning_before_after.md")


if __name__ == "__main__":
    main()