#!/usr/bin/env python
"""20_verify_raw.py - data/raw altındaki ham dosyaların indirildiği günkü gibi durduğunu doğrular.

1) reports/*_download_log.csv dosyalarındaki sha256 değerlerini, diskteki dosyaların şimdiki hash'iyle karşılaştırır.
2) Yargıtay ham jsonl'inin hash'ini reports/raw_yargitay_sha256.txt dosyasına yazar;
   dosya zaten varsa kayıtlı hash ile karşılaştırır (ilk çalıştırma = referans kaydı).

Hiçbir dosyayı değiştirmez (reports/ altına rapor yazar). Çıktı: reports/raw_verify.csv

Kullanım:  python scripts/20_verify_raw.py
"""
import csv
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import load_config  # noqa: E402


def sha256_dosya(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for blok in iter(lambda: f.read(1 << 20), b""):
            h.update(blok)
    return h.hexdigest()


def main():
    cfg = load_config()
    root = Path(__file__).resolve().parent.parent
    raw = root / cfg["paths"]["raw"]
    rep = root / cfg["paths"]["reports"]
    loglar = sorted(rep.glob("*_download_log.csv"))
    if not loglar:
        print("reports/ altında *_download_log.csv bulunamadı.")
        return

    satirlar = []
    for lg in loglar:
        with open(lg, encoding="utf-8-sig", newline="") as fh:
            okuyucu = csv.DictReader(fh)
            kolonlar = {k.lower(): k for k in (okuyucu.fieldnames or [])}
            if "sha256" not in kolonlar or "path" not in kolonlar:
                print(f"{lg.name}: sha256/path sütunu yok, atlandı. Sütunlar: {list(kolonlar)}")
                continue
            for r in okuyucu:
                satirlar.append({"sha256": r.get(kolonlar["sha256"], ""), "path": r.get(kolonlar["path"], ""),
                                 "status": r.get(kolonlar.get("status", ""), "ok")})
    k_sha, k_path, k_status = "sha256", "path", "status"

    # yol çözümlenemezse dosya adıyla data/raw altında ara
    indeks = {}
    for p in raw.rglob("*.pdf"):
        indeks.setdefault(p.name.lower(), []).append(p)

    sonuclar, sayac = [], {"OK": 0, "DEGISMIS": 0, "DOSYA_YOK": 0, "HASH_YOK": 0}
    bilinen = set()
    for r in satirlar:
        if not str(r.get(k_status, "")).startswith("ok"):
            continue
        beklenen = (r.get(k_sha) or "").strip()
        yol_ = Path((r.get(k_path) or "").strip().replace("\\", "/"))
        if not yol_.is_absolute():
            yol_ = root / yol_
        if not yol_.exists():
            adaylar = indeks.get(yol_.name.lower(), [])
            yol_ = adaylar[0] if len(adaylar) == 1 else yol_
        if not yol_.exists():
            durum = "DOSYA_YOK"
        elif not beklenen:
            durum = "HASH_YOK"
            bilinen.add(yol_.name.lower())
        else:
            bilinen.add(yol_.name.lower())
            durum = "OK" if sha256_dosya(yol_) == beklenen else "DEGISMIS"
        sayac[durum] += 1
        sonuclar.append([yol_.name, durum, beklenen[:12]])

    fazla = [n for n in indeks if n not in bilinen]
    with open(rep / "raw_verify.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["dosya", "durum", "kayitli_sha256_ilk12"])
        w.writerows(sonuclar)
        for n in fazla:
            w.writerow([n, "LOGDA_YOK", ""])

    print("PDF doğrulama:", sayac, f"| download log'unda olmayan PDF: {len(fazla)}")
    for ad, durum, _ in sonuclar:
        if durum not in ("OK",):
            print(f"  {durum}: {ad}")
    for n in fazla:
        print(f"  LOGDA_YOK: {n}")

    # Yargıtay ham jsonl
    yj = raw / "yargitay" / "yargitay_tuketici_raw.jsonl"
    kayit = rep / "raw_yargitay_sha256.txt"
    if yj.exists():
        h = sha256_dosya(yj)
        if kayit.exists():
            eski = kayit.read_text(encoding="utf-8").split()[0]
            print("Yargıtay jsonl:", "OK (kayıtlı hash ile aynı)" if eski == h else "DEGISMIS!")
        else:
            kayit.write_text(f"{h}  {yj.name}\n", encoding="utf-8")
            print(f"Yargıtay jsonl hash'i ilk kez kaydedildi -> {kayit.name}")
    print("Rapor: reports/raw_verify.csv")


if __name__ == "__main__":
    main()