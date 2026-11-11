#!/usr/bin/env python
"""19_pii_scan.py - corpus ve instruction verisinde kişisel veri taraması.

SADECE TESPİT EDER, hiçbir veriyi değiştirmez. Aranan kalıplar:
  e-posta, TR cep telefonu, geçerli TC kimlik numarası (kontrol basamağı doğrulamalı), TR IBAN.
Bulunan değerler raporda MASKELİ yazılır (ör. 12*******01).

Regex ile İSİM tespiti yapılamaz. Bu yüzden Yargıtay kararlarından rastgele
örnekler reports/pii_isim_kontrol.csv'ye yazılır; ilk satırları elle okuyup
kararların anonimleştirilmiş olup olmadığını Dataset Card'a not edin.

Kullanım:  python scripts/19_pii_scan.py [--isim-n 30] [--seed 42]
Çıktı: reports/pii_scan.csv, reports/pii_ozet.csv, reports/pii_isim_kontrol.csv
"""
import argparse
import csv
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import load_config  # noqa: E402

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
TELEFON = re.compile(r"(?<!\d)(?:\+?90[\s-]?)?0?\(?5\d{2}\)?[\s.-]?\d{3}[\s.-]?\d{2}[\s.-]?\d{2}(?!\d)")
TCKN_ADAY = re.compile(r"(?<![\d.,/])\d{11}(?!\d)")
IBAN = re.compile(r"\bTR\s?\d{2}(?:\s?\d{4}){5}\s?\d{2}\b", re.I)


def tckn_gecerli(s: str) -> bool:
    if len(s) != 11 or s[0] == "0":
        return False
    d = [int(c) for c in s]
    if ((sum(d[0:9:2]) * 7) - sum(d[1:8:2])) % 10 != d[9]:
        return False
    return sum(d[:10]) % 10 == d[10]


def maske(m: str) -> str:
    m = m.strip()
    return m[:2] + "*" * max(len(m) - 4, 1) + m[-2:] if len(m) > 4 else "****"


def hepsini_maskele(parca: str) -> str:
    """Bağlam kesitindeki TÜM kişisel veri kalıplarını maskeler (rapora ham veri sızmasın)."""
    for rx in (EMAIL, TELEFON, IBAN, TCKN_ADAY):
        parca = rx.sub(lambda m: maske(m.group(0)), parca)
    return parca


def tara(text: str):
    for ad, rx in (("email", EMAIL), ("telefon", TELEFON), ("iban", IBAN)):
        for m in rx.finditer(text):
            yield ad, m
    for m in TCKN_ADAY.finditer(text):
        if tckn_gecerli(m.group(0)):
            yield "tckn", m


def kayitlar(root: Path, final: Path):
    for split in ("train", "validation", "test"):
        f = final / f"{split}.jsonl"
        if f.exists():
            with open(f, encoding="utf-8") as fh:
                for l in fh:
                    if l.strip():
                        r = json.loads(l)
                        yield f"corpus:{split}", r.get("document_id", "?"), r.get("source", "?"), r.get("text", "")
    ins = root / "data" / "instruction"
    if ins.exists():
        for f in sorted(ins.glob("raw_*.jsonl")):
            with open(f, encoding="utf-8") as fh:
                for l in fh:
                    if l.strip():
                        r = json.loads(l)
                        yield (f"instruction:{f.stem}", r.get("id", "?"), r.get("source_document", "?"),
                               (r.get("instruction") or "") + "\n" + (r.get("response") or ""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--isim-n", type=int, default=30)
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()

    cfg = load_config()
    root = Path(__file__).resolve().parent.parent
    final, rep = root / cfg["paths"]["final"], root / cfg["paths"]["reports"]
    rep.mkdir(parents=True, exist_ok=True)

    bulgular, sayac, taranan = [], Counter(), Counter()
    yargitay_havuz = []
    for kume, kid, kaynak, text in kayitlar(root, final):
        taranan[kume] += 1
        if kume.startswith("corpus") and "yargitay" in str(kaynak).lower():
            yargitay_havuz.append((kid, text))
        for tur, m in tara(text):
            sayac[(kume, tur)] += 1
            bag = (hepsini_maskele(text[max(0, m.start() - 30):m.start()]) + "[" + maske(m.group(0)) + "]"
                   + hepsini_maskele(text[m.end():m.end() + 30]))
            bulgular.append([kume, kid, kaynak, tur, maske(m.group(0)), bag.replace("\n", " ")])

    with open(rep / "pii_scan.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["kume", "kayit_id", "kaynak", "tur", "maskeli_deger", "baglam"])
        w.writerows(bulgular)
    with open(rep / "pii_ozet.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["kume", "taranan_kayit", "tur", "bulgu"])
        for kume, n in sorted(taranan.items()):
            turler = {t: c for (k, t), c in sayac.items() if k == kume}
            if not turler:
                w.writerow([kume, n, "-", 0])
            for t, c in turler.items():
                w.writerow([kume, n, t, c])

    rnd = random.Random(a.seed)
    isim_yolu = rep / "pii_isim_kontrol.csv"
    if isim_yolu.exists():
        # Elle işaretlenmiş isim kontrolü silinmesin: dosyada işaret varsa yeni örneklem ayrı dosyaya yazılır.
        with open(isim_yolu, encoding="utf-8-sig", newline="") as fh:
            isaretli = any((r.get("gercek_isim_var_mi (E/H)") or "").strip() for r in csv.DictReader(fh))
        if isaretli:
            isim_yolu = rep / "pii_isim_kontrol_yeni.csv"
            print("UYARI: reports/pii_isim_kontrol.csv'de işaretli satırlar var, üzerine yazılmadı. "
                  "Yeni örneklem pii_isim_kontrol_yeni.csv dosyasına yazıldı.")
    with open(isim_yolu, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["document_id", "ilk_500_karakter", "gercek_isim_var_mi (E/H)", "not"])
        for kid, text in rnd.sample(yargitay_havuz, min(a.isim_n, len(yargitay_havuz))):
            w.writerow([kid, text[:500].replace("\n", " "), "", ""])

    print("Taranan:", dict(taranan))
    print("Bulgu sayıları:", dict(sayac) if sayac else "hiç bulgu yok")
    print("Raporlar: reports/pii_scan.csv, pii_ozet.csv, pii_isim_kontrol.csv")


if __name__ == "__main__":
    main()