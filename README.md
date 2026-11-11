# Tüketici Hukuku Türkçe Dil Modeli

Türk tüketici hukuku (6502 sayılı Kanun) alanında, sıradan tüketicinin sorularını kanun ve emsal kararlara dayanarak Türkçe cevaplayan ve alan dışı sorularda sınırını söyleyen bir dil modeli için veri hazırlama aşaması. Bu depo iki veri setini ve onları üreten pipeline'ı içerir:

- **Domain Corpus v1.0:** 2.803 doküman, 6,62M token (Qwen2.5 tokenizer). Continued pretraining için. Ayrıntı: [`DATASET_CARD.md`](DATASET_CARD.md)
- **Instruction Dataset v1.0:** 8 görev türünde 3.278 talimat-cevap örneği (133'ü elle doğrulanmış). SFT için. Ayrıntı: [`INSTRUCTION_CARD.md`](INSTRUCTION_CARD.md)

Raporlar: [`reports/istatistik_raporu.md`](reports/istatistik_raporu.md), [`reports/kalite_kontrol_raporu.md`](reports/kalite_kontrol_raporu.md), [`reports/cleaning_before_after.md`](reports/cleaning_before_after.md). Kaynak listesi: [`reports/sources.csv`](reports/sources.csv). Çalışma günlüğü: [`experiments.md`](experiments.md).

Hazırlayan: Mustafa Enes Koçaslan. Danışman: Doç. Dr. Asım Sinan Yüksel.

## Klasör yapısı

```
data/raw/              indirilen orijinal dosyalar (değiştirilmez, depoda yok)
data/extracted/        çıkarılmış metin (depoda yok)
data/cleaned/          temizlenmiş metin (depoda yok)
data/filtered/         filtrelenmiş metin
data/csv/              elle aktarılan iki tablo (Satış Sonrası Hizmetler ek listesi, 6502 md. 77 ceza tablosu)
data/instruction/      ham instruction üretimleri (raw_*.jsonl) ve elenenler (removed/)
data/final/            teslim edilen veri setleri
manuel_duzeltmeler/
ornek_veri/            depoda formatı gösteren küçük örnekler (33_ornek_veri.py)
reports/               log'lar, özet dosyalar, elle kontrol CSV'leri, raporlar
scripts/               numaralı pipeline script'leri + common.py (config okuma, log, yol yardımcıları)
config.yaml            yollar, kaynak belge listeleri, Yargıtay tarama parametreleri ve regex'ler
requirements.txt
```

## Kurulum

Python 3.14 ile çalıştırıldı.

```
pip install -r requirements.txt
```

Instruction üretimi (`11_generate_instructions.py`) için Gemini API anahtarı `API_KEY` ortam değişkeninde olmalıdır. Tokenizer yalnızca token saymak için indirilir; PyTorch gerekmez.

## Pipeline

Bütün komutlar proje kök klasöründen çalıştırılır. Her script `reports/<script adı>.log` dosyasına log yazar; elenen her doküman ya da örnek nedeniyle birlikte `reports/` altına kaydedilir.

**Domain Corpus**

| Adım | Komut | Ne yapar |
|---|---|---|
| 1 | `python scripts/01_download.py all` | Mevzuat, AYM, HİGM PDF'lerini indirir, TBMM dosyalarını doğrular, Yargıtay veri setini tarar (~1 saat, kesilirse kaldığı yerden devam eder), `reports/sources.csv` üretir |
| 2 | `python scripts/02_extract.py all` | PDF'lerden metin çıkarır (pdfplumber), Yargıtay karar gövdesini ayırır |
| 3 | `python scripts/03_clean.py all` | Header/footer, kısa satır, NFKC, whitespace, bozuk kodlama ve kuruma özel temizlik |
| 4 | `python scripts/04_filter.py all` | too_short, wrong_language, alan dışı (ceza dairesi, kanun atfı yok) |
| 5 | `python scripts/05_deduplicate.py` | SHA-256 exact + MinHash/LSH + gerçek Jaccard ≥ 0,83 near duplicate (Yargıtay) |
| 6 | `python scripts/06_split.py --seed 42` | Doküman düzeyinde %90/%5/%5, JSONL'e çevirme |
| 7 | `python scripts/07_token_count.py` | Küme ve kaynak bazında token dağılımı |
| 8 | `python scripts/08_token_report.py --esik 32768` | Eşiği aşan dokümanların listesi |
| 9 | `python scripts/09_chunk.py --esik 28000` | Uzun dokümanları MADDE / paragraf sınırlarından böler |
| 10 | `python scripts/17_enrich_metadata.py --tokenizer Qwen/Qwen2.5-7B-Instruct --apply` | title, url, yıl, dil, alt konu, token_count |
| 11 | `python scripts/27_mask_pii.py --apply` | Bulunan kişisel verileri maskeler |

**Instruction Dataset**

| Adım | Komut | Ne yapar |
|---|---|---|
| 12 | `python scripts/11_generate_instructions.py --gorev <görev> --adet <n>` | Gemini ile talimat-cevap üretimi |
| 13 | `python scripts/24_remap_instruction_sources.py --apply` | Kaynağı dedup'ta elenen örnekleri temsilci karara eşler |
| 14 | `python scripts/25_verify_citations.py --apply` | Alıntı, esas no ve madde no doğrulaması |
| 15 | `python scripts/26_remove_suspicious.py --apply` | Atfı doğrulanamayan örnekleri çıkarır |
| 16 | `python scripts/28_build_instruction_dataset.py --baglam-ekle --tokenizer Qwen/Qwen2.5-7B-Instruct --kaynak-dogrula tanim_aciklama --elle-kontrol reports/instruction_kalite_ornek.csv --dogrulayan "Mustafa Enes Koçaslan"` | Otomatik kontroller, bağlam ekleme, kaynak doğrulama, elle kontrol sonuçları, corpus'a bağlı split |

**Rapor ve kontrol**

| Komut | Ne yapar |
|---|---|
| `python scripts/31_istatistik_raporu.py --tokenizer-etiketi "Qwen/Qwen2.5-7B-Instruct"` | İstatistik raporu (`reports/istatistik_raporu.md`, `istatistik_ozet.json`) |
| `python scripts/29_corpus_kalite_ornek.py` / `--rapor` | Corpus elle kontrol örneklemi ve oranları |
| `python scripts/30_instruction_kalite_ornek.py` / `--rapor` | Instruction elle kontrol örneklemi ve oranları |
| `python scripts/18_before_after.py` | Temizlik öncesi / sonrası örnekleri |
| `python scripts/19_pii_scan.py` | E-posta, telefon, TCKN, IBAN taraması |
| `python scripts/20_verify_raw.py` | Ham dosyaların SHA-256 doğrulaması |
| `python scripts/21_check_clean_rules.py` | Temizlik kurallarının sildiği bilginin ölçümü |
| `python scripts/22_dedup_inceleme.py` | Yakın kopya çiftleri ve eşik duyarlılığı |
| `python scripts/23_instruction_kaynak_kontrol.py` | Instruction kaynaklarının corpus'ta olup olmadığı |
| `python scripts/10_statistics.py` | Kısa aşama özeti (`reports/pipeline_ozet.csv`) |
| `python scripts/33_ornek_veri.py` | Depo için küçük örnek dosyalar (`ornek_veri/`): kaynak başına 2 corpus kaydı; görev başına 2 instruction örneği (biri Yargıtay, biri mevzuat/AYM/HİGM/TBMM) |
| `python scripts/32_atif_elenen_geri_yukle.py --yaz` | 26 ile çıkarılan örneklerin listesini `_backup_before_remove` yedeğinden yeniden kurar |

Varsayılan olarak veri değiştiren script'ler (17, 24, 25, 26, 27) önce DRY-RUN çalışır; değişiklik `--apply` ile yapılır ve değiştirilen dosyaların yedeği alınır. Rastgelelik içeren bütün adımlarda seed 42 kullanılır. LLM üretimi (adım 12) deterministik değildir; bu yüzden ham üretimler `data/instruction/raw_*.jsonl` içinde saklanır ve sonraki adımlar onlardan yeniden üretilebilir.

## Veri erime akışı

### Domain Corpus

**3.164 ham dokümandan extraction sonrası 3.164, temizleme ve filtreleme sonrası 3.101, tekrar ayıklama sonrası 2.803 doküman kaldı.**

| Kaynak | Ham | Extraction başarılı | Filtreleme sonrası | Exact duplicate | Near duplicate | Final |
|---|---|---|---|---|---|---|
| Mevzuat ve kılavuzlar | 33 | 33 | 33 | - | - | 33 |
| TBMM | 6 | 6 | 6 | - | - | 6 |
| AYM | 12 | 12 | 12 | - | - | 12 |
| HİGM | 8 | 8 | 8 | - | - | 8 |
| Yargıtay | 3.105 | 3.105 | 3.042 | −60 | −238 | 2.744 |
| **Toplam** | **3.164** | **3.164** | **3.101** | **−60** | **−238** | **2.803** |

| Aşama | Çıkarma nedeni | Doküman |
|---|---|---|
| Filtreleme | `ceza_dairesi` (ceza dairesi kararı, alan dışı) | 43 |
| Filtreleme | `kanun_atfi_yok` (6502/4077 yalnızca numara olarak geçiyor) | 20 |
| Tekrar ayıklama | `exact_duplicate` (SHA-256) | 60 |
| Tekrar ayıklama | `near_duplicate` (MinHash + Jaccard ≥ 0,83) | 238 |

Yargıtay'ın 3.105 ham kararı, Hugging Face veri setinden tüketici hukuku kriterleriyle seçilen kararlardır (seçim ayrıntısı `DATASET_CARD.md`, Veri toplama). PDF kaynaklarında (mevzuat, TBMM, AYM, HİGM) extraction ya da filtrelemede kayıp olmadı; bu belgeler tek tek seçildiği için tekrar ayıklamaya girmez. 28.000 token'ı aşan 6 doküman 19 parçaya bölündü (2.816 kayıt); doküman düzeyinde ayrım train 2.521 / validation 141 / test 141.

### Instruction Dataset

**3.511 üretilen örnekten atıf doğrulama sonrası 3.476, tekrar ve elle kontrol elemesi sonrası 3.427, bağlam desteği kontrolü sonrası 3.319, kaynak doğrulama sonrası 3.278 örnek kaldı.**

| Aşama | Elenen | Kalan |
|---|---|---|
| Gemini ile üretim | | 3.511 |
| Atıf doğrulama (25, 26): kaynakta olmayan alıntı / esas / madde no | −35 | 3.476 |
| Aynı talimat + aynı kaynak tekrarı (28) | −2 | |
| Elle kontrolde hatalı bulunan (28 `--elle-kontrol`) | −47 | 3.427 |
| Metne dayanan cevap kaynak kesitte desteklenmiyor (28 `--baglam-ekle`) | −108 | 3.319 |
| Bağlamsız tanım cevabı kaynakta desteklenmiyor (28 `--kaynak-dogrula`) | −41 | **3.278** |

Görev türüne göre ayrıntı `INSTRUCTION_CARD.md` içindedir.

## Veri dosyalarının yeri

`data/` klasörü (ham PDF'ler, ara çıktılar, final veri setleri ve ham instruction üretimleri) depoya konmaz; yerelde proje klasöründe durur ve final dönemi öncesinde Hugging Face'e yüklenecektir. Depoda yalnızca elle hazırlanmış ve yeniden üretilemeyen küçük dosyalar (`data/csv/` altındaki iki tablo, `data/instruction/hedef_dagilim.json`) ve formatı gösteren örnekler (`ornek_veri/`) bulunur. `data/raw`, `data/extracted`, `data/cleaned` ve `data/final` corpus pipeline'ı (1–11. adımlar) ile yeniden üretilebilir. TBMM PDF'leri elle indirildiği için adları `config.yaml`'daki `tbmm` listesindedir. Ham instruction üretimleri (`data/instruction/raw_*.jsonl`) LLM çıktısı olduğundan yeniden üretilemez; bu dosyalar yedeklenmelidir.

## Lisans

Kaynakların tamamı resmî metin (kanun, yönetmelik, kılavuz, mahkeme kararı, yasama belgesi; FSEK md. 31) ve CC0-1.0 lisanslı bir Hugging Face veri setidir. Ayrıntı `DATASET_CARD.md` ve `reports/sources.csv` içindedir. Veri setleri akademik amaçla hazırlanmıştır.
