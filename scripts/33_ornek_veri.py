#!/usr/bin/env python
"""33_ornek_veri.py - Git deposuna konacak küçük örnek veri dosyalarını üretir (rehber bölüm 13).

Büyük veri dosyaları depoya konmaz; depoda formatı gösteren küçük örnekler bulunur.
  ornek_veri/corpus_ornek.jsonl        her kaynaktan 2 kayıt (metin ilk 1.500 karakterle kısaltılır)
  ornek_veri/instruction_ornek.jsonl   her görev türünden 2 örnek: biri Yargıtay kararından, biri mevzuat / AYM /
                                       HİGM / TBMM belgesinden (kaynak türleri görevler arasında dönüşümlü seçilir;
                                       her grupta önce elle doğrulanmış örnek). Uzun talimatlar (eklenen kaynak
                                       metin) 2.000 karakterle kısaltılır.
Veriyi DEĞİŞTİRMEZ. Seçim deterministiktir (dosya sırası).

Kullanım (proje kökünden):  python scripts/33_ornek_veri.py
"""
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FINAL = ROOT / "data" / "final"
CIKTI = ROOT / "ornek_veri"
KISALT = 1500


def oku(p):
    with open(p, encoding="utf-8") as fh:
        for l in fh:
            if l.strip():
                yield json.loads(l)


def main():
    CIKTI.mkdir(exist_ok=True)
    kaynak = defaultdict(list)
    for s in ("train", "validation", "test"):
        for r in oku(FINAL / f"{s}.jsonl"):
            if len(kaynak[r.get("source")]) < 2:
                if len(r.get("text") or "") > KISALT:
                    r["text"] = r["text"][:KISALT]
                    r["text_kisaltildi"] = True
                kaynak[r.get("source")].append(r)
    with open(CIKTI / "corpus_ornek.jsonl", "w", encoding="utf-8") as fo:
        for rs in kaynak.values():
            for r in rs:
                fo.write(json.dumps(r, ensure_ascii=False) + "\n")

    def ktur(r):
        sd = str(r.get("source_document") or "")
        return sd.split(":", 1)[0] if ":" in sd else "?"

    def kisalt(r):
        r = dict(r)
        if len(r.get("instruction") or "") > 2000:
            r["instruction"] = r["instruction"][:2000] + " …"
            r["messages"] = [dict(m, content=(m["content"][:2000] + " …") if m.get("role") == "user"
                                  and len(m.get("content") or "") > 2000 else m["content"]) for m in r.get("messages") or []]
            r["ornekte_kisaltildi"] = True
        return r

    kayitlar = list(oku(FINAL / "instruction_v1.0.jsonl"))
    gruplar = defaultdict(lambda: defaultdict(list))      # görev -> kaynak türü -> örnekler
    for r in sorted(kayitlar, key=lambda x: (not x.get("verified"), str(x.get("id")))):
        gruplar[r.get("task_type")][ktur(r)].append(r)
    diger_kullanim = defaultdict(int)                       # mevzuat / aym / higm / tbmm dönüşümlü
    secilen = []
    for gorev in sorted(gruplar):
        g = gruplar[gorev]
        if gorev == "kapsam_disi":                          # kaynak içeriksel değil: iki farklı konu yeter
            secilen += [r for t in sorted(g) for r in g[t]][:2]
            continue
        if g.get("yargitay"):
            secilen.append(g["yargitay"][0])
        digerleri = sorted((t for t in g if t not in ("yargitay", "?") and g[t]), key=lambda t: (diger_kullanim[t], t))
        if digerleri:
            diger_kullanim[digerleri[0]] += 1
            secilen.append(g[digerleri[0]][0])
        elif g.get("yargitay") and len(g["yargitay"]) > 1:
            secilen.append(g["yargitay"][1])
    with open(CIKTI / "instruction_ornek.jsonl", "w", encoding="utf-8") as fo:
        for r in secilen:
            fo.write(json.dumps(kisalt(r), ensure_ascii=False) + "\n")
    tur_say = defaultdict(int)
    for r in secilen:
        tur_say[ktur(r)] += 1
    print(f"Yazıldı: ornek_veri/corpus_ornek.jsonl ({sum(map(len, kaynak.values()))} kayıt), "
          f"ornek_veri/instruction_ornek.jsonl ({len(secilen)} örnek; kaynak türü: {dict(tur_say)})")


if __name__ == "__main__":
    main()
