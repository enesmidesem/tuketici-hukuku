"""
03_clean.py — çıkarılan ham metni temizler, data/cleaned altına yazar.
Kurallar:
  1) Tekrarlayan satır tespiti  -> header/footer kalıntılarını siler
  2) Whitespace normalizasyonu  -> ardışık boşluk/satır sonu teke iner
  3) Unicode NFKC                -> karakter varyantlarını tek biçime çeker
  4) Satır uzunluğu eşiği        -> 20 karakterden kısa YALNIZ satırları eler
  5) Kurum Özel Kuralları        -> TBMM, AYM, Yargıtay/HİGM özel gürültüleri
  6) Tablo/Metin Dönüşümleri     -> 6502 ve Satış Sonrası Yönetmeliği için CSV birleştirme
  7) Bozuk kodlama düzeltme      -> cp1254 metnin Latin-1 okunmasından doğan ð/Ý/þ... harflerini düzeltir
  (Kasım 2026 düzeltmeleri: A-F, kodda "# DÜZELTME" ile işaretli)

Kullanım:
  python scripts/03_clean.py mevzuat
  python scripts/03_clean.py yargitay
  python scripts/03_clean.py tbmm
  python scripts/03_clean.py aym
  python scripts/03_clean.py higm
  python scripts/03_clean.py all
"""
import argparse
import csv
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

from common import get_logger, load_config, yol

SATIR_ESIGI = 20

YAPI_BASLIGI_RX = re.compile(
    r"^(MADDE\s+\d+|GEÇİCİ\s+MADDE\s+\d+|EK\s+MADDE\s+\d+|"
    r"(BİRİNCİ|İKİNCİ|ÜÇÜNCÜ|DÖRDÜNCÜ|BEŞİNCİ|ALTINCI|YEDİNCİ|SEKİZİNCİ|DOKUZUNCU|ONUNCU)\s+"
    r"(KISIM|BÖLÜM|KİTAP|CİLT)|EK\s*-?\s*\d*|EK\s+\d+\s*/\s*\d+)\s*[:.]?\s*$",
    re.IGNORECASE,
)

# Font kerning nedeniyle harfler arası boşluk girmiş başlık satırları
# (ör. "3 . H U K U K D A R E S İ", "H U K U K D A R E S İ").
# En az 6 ayrı büyük harf/rakam/nokta token'ı gerekir; "T . C ." gibi kısa (4 token) satırlar
# eşiğin altında kalır. Boşluk olarak yalnızca [ \t] kullanılır, \s kullanılmaz: aksi halde
# alt alta tek rakam/harf satırları (1\n2\n3\n4\n5\n6) tek eşleşme sayılıp silinirdi.
SEYREK_HARF_BASLIK_RX = re.compile(
    r"^[ \t]*(?:[A-ZÇĞİÖŞÜÂ0-9.][ \t]+){5,}[A-ZÇĞİÖŞÜÂ0-9.][ \t]*$", re.MULTILINE
)

# DÜZELTME (D): Bazı PDF'lerde (ör. tbmm_kanun_6502_orijinal) metin cp1254 (Türkçe Windows)
# yerine Latin-1 okunmuş: ğ->ð, Ğ->Ð, ı->ý, İ->Ý, ş->þ, Ş->Þ. Bu 6 harf Türkçe metinde hiç
# geçmediği için eşleme güvenlidir. Yanlışlıkla yabancı özel isimlere dokunmamak için dokümanda
# en az _BOZUK_ESIK adet şüpheli harf varsa uygulanır.
_BOZUK_KODLAMA = str.maketrans("ðÐýÝþÞ", "ğĞıİşŞ")
_BOZUK_HARF_RX = re.compile("[ðÐýÝþÞ]")
_BOZUK_ESIK = 5

def _bozuk_kodlama_duzelt(text: str) -> str:
    if len(_BOZUK_HARF_RX.findall(text)) >= _BOZUK_ESIK:
        return text.translate(_BOZUK_KODLAMA)
    return text

# DÜZELTME (C): "MADDE n" satırından hemen önce gelen kısa madde başlıkları (Yürürlük, Tanımlar,
# Cayma hakkı...) bilgi taşır; 20 karakter kuralıyla silinmemeli. Sayfa numaraları silinmeye devam eder.
_MADDE_SATIRI_RX = re.compile(r"^(GEÇİCİ\s+|EK\s+)?MADDE\s+\d+", re.IGNORECASE)
_SAYFA_NO_RX = re.compile(r"^(sayfa|page)\b", re.IGNORECASE)
_HARF_RX = re.compile(r"[A-Za-zÇĞİÖŞÜçğıöşü]")

def _madde_basligi_mi(gov: str, satirlar: list[str], i: int) -> bool:
    if not _HARF_RX.search(gov) or _SAYFA_NO_RX.match(gov):
        return False
    for sonraki in satirlar[i + 1:]:
        sonraki = sonraki.strip()
        if sonraki:
            return bool(_MADDE_SATIRI_RX.match(sonraki))
    return False

def _whitespace_normalize(text: str) -> str:
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()

def _nfkc(text: str) -> str:
    return unicodedata.normalize("NFKC", text)

def _tekrarlayan_satirlari_sil(sayfalar: list[str]) -> tuple[list[str], int]:
    aday_sayisi = Counter()
    for sayfa in sayfalar:
        satirlar = [s.strip() for s in sayfa.split("\n") if s.strip()]
        kenar = set(satirlar[:2] + satirlar[-2:])
        for s in kenar:
            aday_sayisi[s] += 1
    esik = max(2, len(sayfalar) // 2)
    header_footer = {s for s, c in aday_sayisi.items() if c >= esik}

    temiz_sayfalar, silinen = [], 0
    for sayfa in sayfalar:
        satirlar = sayfa.split("\n")
        kalanlar = []
        for s in satirlar:
            if s.strip() in header_footer:
                silinen += 1
                continue
            kalanlar.append(s)
        temiz_sayfalar.append("\n".join(kalanlar))
    return temiz_sayfalar, silinen

def _kisa_tek_satirlari_sil(text: str) -> tuple[str, int]:
    satirlar = text.split("\n")
    kalanlar, silinen = [], 0
    for i, s in enumerate(satirlar):
        gov = s.strip()
        if YAPI_BASLIGI_RX.match(gov):
            kalanlar.append(s)
            continue
        if 0 < len(gov) < SATIR_ESIGI and not re.search(r"[.,;:]", gov):
            if _madde_basligi_mi(gov, satirlar, i):  # DÜZELTME (C)
                kalanlar.append(s)
                continue
            silinen += 1
            continue
        kalanlar.append(s)
    return "\n".join(kalanlar), silinen

def _tbmm_ozel_temizlik(text: str) -> str:
    text = re.sub(r'Türkiye Büyük Millet Meclisi \(S\. Sayısı: \d+\).*?\n?', '', text, flags=re.IGNORECASE)
    text = re.sub(r'^\s*[-–]\s*\d+\s*[-–]\s*$', '', text, flags=re.MULTILINE)
    text = re.sub(r'([a-zğüşıöçA-ZĞÜŞİÖÇ])-\s*\n\s*([a-zğüşıöçA-ZĞÜŞİÖÇ])', r'\1\2', text)
    text = re.sub(r'\(Muhalefet şerhim? var(?:dır)?(?:,.*?)?\)', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\(Bu raporun özel sözcüsü\)', '', text, flags=re.IGNORECASE)
    text = re.sub(r'son imzada bulunmadı\)', '', text, flags=re.IGNORECASE)
    # DÜZELTME (B): Artık yalnızca bu unvanlardan oluşan İMZA SATIRLARI silinir. (IGNORECASE eklendi)
    text = re.sub(r'^[ \t]*(?:(?:Başkan|Başkanvekili|Sözcü|Kâtip|Üye)[ \t]*)+$', '', text, flags=re.MULTILINE|re.IGNORECASE)
    return text

def _mahkeme_ozel_temizlik(text: str) -> str:
    text = SEYREK_HARF_BASLIK_RX.sub("", text)
    text = re.sub(r'Bu belge 5070 sayılı Yasa hükümlerine göre elektronik olarak imzalanmıştır\.', '', text, flags=re.IGNORECASE)
    text = re.sub(r'^(Esas|Karar)\s+(No|Sayısı)\s*:\s*\d+(/\d+)?\s*$', '', text, flags=re.MULTILINE|re.IGNORECASE)
    
    # DÜZELTME (A): ".*$" kaldırıldı, böylece hukuki paragraflar (Yargıtay (Kapatılan) 19. Hukuk Dairesi...) silinmekten kurtuldu. 
    # Yalnızca T.C. YARGITAY, YARGITAY KARARI vb. bağımsız başlıklar silinir.
    text = re.sub(r'^[T\.\sC\.]*\s*Y\s*A\s*R\s*G\s*I\s*T\s*A\s*Y\s*(?:K\s*A\s*R\s*A\s*R\s*I|İ\s*L\s*[AÂ]\s*M\s*I)?\s*$', '', text, flags=re.MULTILINE|re.IGNORECASE)
    text = re.sub(r'^T\s*Ü\s*R\s*K\s*M\s*İ\s*L\s*L\s*E\s*T\s*İ\s*A\s*D\s*I\s*N\s*A\s*$', '', text, flags=re.MULTILINE|re.IGNORECASE)
    # DÜZELTME (E): imza satırları birden çok unvandan oluşabilir ("Başkan Başkanvekili Başkanvekili",
    # "Başkan Üye Üye Üye Üye"); tek kelimeyle sınırlı kalıp bunları 20 karakter kuralına bırakıyordu.
    text = re.sub(r'^[ \t]*(?:(?:Başkan|Başkanvekili|Üye)[ \t]*)+$', '', text, flags=re.MULTILINE|re.IGNORECASE)
    return text

def _yon_satis_sonrasi_csv_ekle(metin: str, log) -> str:
    csv_yolu = yol("data/csv/yon_satis_sonrasi_ek_liste.csv")
    if not csv_yolu.exists():
        log.warning(f"{csv_yolu.name} bulunamadı, tablo birleştirilemedi!")
        return metin
        
    kesme_noktasi = metin.find("\nEK\n")
    if kesme_noktasi == -1:
        kesme_noktasi = metin.find("SEKTÖR/ÜRÜN")
        
    govde = metin[:kesme_noktasi].rstrip() if kesme_noktasi != -1 else metin
    
    cumleler = ["\n\nEK: 6502 SAYILI KANUN GEREĞİNCE SATIŞ SONRASI HİZMET VERİLMESİ ZORUNLU ÜRÜNLER LİSTESİ\n"]
    with open(csv_yolu, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            cumleler.append(
                f"{row['urun']} ({row['kod']}) için kullanım ömrü {row['kullanim_omru']}, "
                f"azami tamir süresi {row['azami_tamir_suresi']}; "
                f"servis koşulu: {row['servis_sayisi_kosulu']}."
            )
    return govde + "\n".join(cumleler) + "\n"

def _kanun_6502_csv_ekle(metin: str, log) -> str:
    ceza_csv = yol("data/csv/kanun_6502_madde77_ceza_tablosu.csv")
    if not ceza_csv.exists():
        log.warning(f"{ceza_csv.name} bulunamadı, 6502 ceza tablosu birleştirilemedi!")
        return metin

    kesme_noktasi = metin.find("77 NCİ MADDESİNDEKİ İDARİ PARA CEZALARI")
    govde = metin[:kesme_noktasi].rstrip() if kesme_noktasi != -1 else metin

    cumleler = ["\n\n6502 SAYILI KANUNUN 77 NCİ MADDESİNDEKİ İDARİ PARA CEZALARI (2026 YILI GÜNCEL TUTARLARI)\n"]
    with open(ceza_csv, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            yer = row["fikra"]
            if row["bent"]:
                yer += f", {row['bent']}"
            if row["alt_bent"]:
                yer += f", {row['alt_bent']}"
                
            baglam = "Geçici Madde 3 kapsamında (değişiklik öncesi 77 nci madde)" if row["bolum"] == "gecici_madde3_degisiklik_oncesi_77" else "2026 yılı için güncel"
            tutarlar = row["tutarlar_tl"]

            if row["fikra"] == "Dördüncü fıkra" and row["bent"] == "(a) bendi" and row["bolum"] == "2026_guncel":
                cumleler.append(
                    f"{yer} ceza miktarı ({baglam}): bir takvim yılında proje başına azami "
                    f"31.902.048 TL (yıllık üst sınır); her bir işlem veya sözleşme için 22.329 TL."
                )
            elif ";" in tutarlar:
                cumleler.append(
                    f"{yer} için tabloda birden fazla tutar yer almaktadır (kaynak tabloda bu "
                    f"tutarların hangi duruma karşılık geldiği ayrı etiketlenmemiştir, madde 77 "
                    f"metninin ilgili fıkrasına bakılmalıdır) — {baglam}: {tutarlar} TL."
                )
            else:
                cumleler.append(f"{yer} ceza miktarı ({baglam}): {tutarlar} TL.")

    return govde + "\n".join(cumleler) + "\n"

def _genel_txt_klasor_temizle(klasor_adi, ozel_temizlik_fonk, cfg, log):
    kaynak = yol(f"data/extracted/{klasor_adi}", dizin=True)
    hedef = yol(f"data/cleaned/{klasor_adi}", dizin=True)
    sonuc = []
    
    if not kaynak.exists():
        log.warning(f"{klasor_adi} kaynak klasörü bulunamadı: {kaynak}")
        return

    for txt_yolu in sorted(kaynak.glob("*.txt")):
        doc_id = txt_yolu.stem
        hedef_yolu = hedef / f"{doc_id}.txt"
        ham = txt_yolu.read_text(encoding="utf-8")
        ham = _bozuk_kodlama_duzelt(ham)  # DÜZELTME (D)
        
        sayfalar = ham.split("\n\f\n") if "\n\f\n" in ham else [ham]
        if len(sayfalar) > 1:
            sayfalar, hf_silinen = _tekrarlayan_satirlari_sil(sayfalar)
            birlesik = "\n\n".join(sayfalar)
        else:
            birlesik = ham
            hf_silinen = 0
            
        if ozel_temizlik_fonk:
            birlesik = ozel_temizlik_fonk(birlesik)
            
        birlesik, kisa_silinen = _kisa_tek_satirlari_sil(birlesik)
        birlesik = _nfkc(birlesik)
        birlesik = _whitespace_normalize(birlesik)
        
        # CSV Müdahaleleri
        if doc_id == "yon_satis_sonrasi":
            birlesik = _yon_satis_sonrasi_csv_ekle(birlesik, log)
        elif doc_id == "kanun_6502":
            birlesik = _kanun_6502_csv_ekle(birlesik, log)
        
        hedef_yolu.write_text(birlesik, encoding="utf-8")
        sonuc.append(dict(
            doc_id=doc_id, ham_karakter=len(ham), temiz_karakter=len(birlesik),
            header_footer_silindi=hf_silinen, kisa_satir_silindi=kisa_silinen,
            azalma_yuzde=round(100 * (1 - len(birlesik) / max(len(ham), 1)), 1),
        ))
        log.info("%-28s %7d -> %7d karakter (%%%.1f azalma, %d H/F, %d kısa)",
                  doc_id, len(ham), len(birlesik), sonuc[-1]["azalma_yuzde"], hf_silinen, kisa_silinen)

    csv_yolu = yol(f"reports/{klasor_adi}_clean_log.csv")
    if sonuc:
        with open(csv_yolu, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(sonuc[0].keys()))
            w.writeheader()
            w.writerows(sonuc)
    log.info(f"{klasor_adi.upper()} temizlik tamam. Log: {csv_yolu}")

def temizle_yargitay(cfg, log):
    kaynak = yol("data/extracted/yargitay_extracted.jsonl")
    hedef = yol("data/cleaned/yargitay_cleaned.jsonl")
    sayac = Counter()
    
    if not kaynak.exists():
        log.warning("Yargıtay kaynak dosyası bulunamadı: %s", kaynak)
        return
        
    with open(kaynak, encoding="utf-8") as fin, open(hedef, "w", encoding="utf-8") as fout:
        for satir in fin:
            row = json.loads(satir)
            metin = row["text"]
            metin = _bozuk_kodlama_duzelt(metin)  # DÜZELTME (D)
            # DÜZELTME (F): kaynak dataset (HF) her kararın başına bir tırnak işareti koymuş
            # (3105 kaydın 3105'i '"' ile başlıyor, hiçbiri '"' ile bitmiyor). Kaynak biçimlendirme
            # kalıntısıdır, içerik değildir.
            if metin.startswith('"'):
                metin = metin[1:]
            
            metin = _mahkeme_ozel_temizlik(metin)
            metin = _nfkc(metin)
            metin = _whitespace_normalize(metin)
            
            if len(metin) < 200:
                sayac["temizlik_sonrasi_cok_kisa"] += 1
                continue
            row["text"] = metin
            row["char_count"] = len(metin)
            fout.write(json.dumps(row, ensure_ascii=False) + "\n")
            sayac["ok"] += 1
    log.info("Yargıtay temizlik: %s -> %s", dict(sayac), hedef)

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("komut", choices=["mevzuat", "yargitay", "tbmm", "aym", "higm", "all"])
    ap.add_argument("--config")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    
    cfg, log = load_config(a.config), get_logger("03_clean")
    
    if a.komut in ("mevzuat", "all"):
        _genel_txt_klasor_temizle("mevzuat", None, cfg, log)
    if a.komut in ("tbmm", "all"):
        _genel_txt_klasor_temizle("tbmm", _tbmm_ozel_temizlik, cfg, log)
    if a.komut in ("aym", "all"):
        _genel_txt_klasor_temizle("aym", _mahkeme_ozel_temizlik, cfg, log)
    if a.komut in ("higm", "all"):
        _genel_txt_klasor_temizle("higm", _mahkeme_ozel_temizlik, cfg, log)
    if a.komut in ("yargitay", "all"):
        temizle_yargitay(cfg, log)

if __name__ == "__main__":
    main()