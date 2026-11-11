# Tüketici Hukuku Türkçe Domain Corpus v1.0

## Amaç

Bu veri seti, Türk tüketici hukuku (6502 sayılı Tüketicinin Korunması Hakkında Kanun ve ikincil mevzuatı) alanında Türkçe soru cevaplayabilen alana özel bir dil modelinin **continued pretraining (CPT / DAPT)** aşaması için hazırlanmıştır. Modele alanın terimlerini, kanun dilini ve mahkemelerin bu kanunu nasıl uyguladığını öğretmek amaçlanır. Genel amaçlı bir Türkçe corpus ya da hukuki tavsiye kaynağı değildir.

Aynı projede SFT için hazırlanan talimat-cevap seti ayrı bir belgede anlatılmıştır: `INSTRUCTION_CARD.md`.

## Problem ve kapsam

**Problem.** Sıradan tüketiciler cayma hakkı, ayıplı mal, garanti, abonelik iptali gibi günlük sorunlarında haklarını anlaşılır Türkçe ile öğrenebilecekleri, kaynağa dayalı bir araca sahip değil.

**Hedef.** Kanun ve emsal kararlara dayanarak Türkçe soru cevaplayan, alan dışı sorularda sınırını belirten bir dil modeli geliştirmek.

**Kapsam içi.** Cayma hakkı ve mesafeli / iş yeri dışında kurulan sözleşmeler; ayıplı mal ve hizmet; garanti ve satış sonrası hizmetler; abonelik sözleşmeleri; taksitli satış, tüketici kredisi ve konut finansmanı; haksız şartlar; ön ödemeli konut, paket tur ve devre tatil; ticari reklam ve haksız ticari uygulamalar; tüketici hakem heyeti ve tüketici mahkemesi süreci. Ürün güvenliği ve etiketleme mevzuatı (7223 sayılı Kanun, piyasa gözetimi, oyuncak, deterjan, tekstil ve ayakkabı etiketleme yönetmelikleri) tüketicinin güvenli ürün hakkını tamamladığı için destekleyici olarak corpus'a alınmıştır.

**Kapsam dışı.** Kira, iş, aile, miras, ceza ve vergi hukuku; tacirler arası uyuşmazlıklar; dava sonucu tahmini; avukatlık hizmetinin yerine geçecek somut hukuki tavsiye.

**Kullanıcı.** Avukat değil, sıradan tüketici. Model bilgilendirme yapar, hukuki tavsiye vermez.

## Veri kaynakları

| Kaynak | Adres | Tür | Dil | Ham doküman | Final doküman | Lisans / kullanım |
|---|---|---|---|---|---|---|
| Mevzuat ve Ticaret Bakanlığı kılavuzları | mevzuat.gov.tr, tuketici.ticaret.gov.tr | PDF | tr | 33 | 33 | Resmî mevzuat ve kamu yayını; FSEK md. 31 kapsamında koruma dışı |
| Yargıtay kararları | huggingface.co/datasets/mrfg/turkish-court-decisions (alt küme `yargitay`) | JSONL | tr | 3.105 | 2.744 | CC0-1.0 (veri seti sayfasında belirtilmiş); kararlar FSEK md. 31 kapsamında |
| Anayasa Mahkemesi norm denetimi kararları | normkararlarbilgibankasi.anayasa.gov.tr | PDF | tr | 12 | 12 | Mahkeme kararı; FSEK md. 31 |
| HİGM kanun yararına bozma kararları | higm.adalet.gov.tr | PDF | tr | 8 | 8 | Mahkeme kararı; FSEK md. 31 |
| TBMM kanun teklifleri ve gerekçeleri | tbmm.gov.tr | PDF | tr | 6 | 6 | Resmî yasama belgesi; FSEK md. 31 |
| **Toplam** | | | | **3.164** | **2.803** | |

Kaynak listesinin makinece okunur hâli `reports/sources.csv` dosyasındadır. Her kaynağın neden alındığı:

- **Mevzuat:** Kanunun kendisi ve uygulama yönetmelikleri birincil kaynaktır. Liste, Ticaret Bakanlığı'nın 6502 mevzuat sayfasından alınmıştır. Tüketici Konseyi, Reklam Konseyi, bilirkişilik, raportörlük ve idari para cezası tebliğleri gibi tüketicinin sorusuna cevap içermeyen idari metinler bilerek alınmamıştır.
- **Yargıtay:** Kanunun somut uyuşmazlıklarda nasıl uygulandığını ve içtihadı gösterir.
- **AYM:** 6502 sayılı Kanun hükümlerinin anayasaya uygunluğuna dair gerekçeleri içerir.
- **HİGM:** Tüketici hakem heyeti kararlarındaki uygulama hatalarını ve yorum farklarını gösterir.
- **TBMM:** Kanun maddelerinin amacını ve yasa koyucunun iradesini açıklayan gerekçeleri içerir.

### Kaynak dengesizliği ve gerekçesi

Final dokümanların %97,9'u, token'ların %86,0'ı Yargıtay kararıdır. Rehber tek kaynağın baskınlığının gerekçelendirilmesini istediği için bunu açıkça belirtiyoruz:

- Ticaret Bakanlığı'nın tüketici mevzuatı sayfalarında listelenen 52 belge incelendi (`reports/mevzuat_kesif.csv`); tüketicinin sorusuna cevap içermeyen idari metinler çıkarılarak 33 belge seçildi. Mevzuat tarafında sayı alanın yapısıyla sınırlıdır; dengesizlik eksik toplamadan değil, bir alandaki kanun ve yönetmelik sayısının o kanunu uygulayan mahkeme kararlarından çok az olmasından gelir.
- Doküman sayısı yanıltıcıdır: bir mevzuat belgesi ortalama 10.008 token iken bir Yargıtay kararı ortalama 2.074 token'dır. Token bazında Yargıtay dışı kaynaklar corpus'un %14'ünü oluşturur.
- Kararlar, modelin "kanun ne diyor" bilgisini "somut olayda nasıl uygulanıyor" bilgisiyle tamamlar.
- Yargıtay kararlarının yıl başına alınma sınırı (2014 öncesi 60, sonrası 3.000) tek bir döneme yığılmayı sınırlamak için konmuştur.

## Veri toplama

Bütün kaynaklar `scripts/01_download.py` ile indirildi (TBMM'de elle indirilen dosyalar doğrulandı). Ham dosyalar `data/raw/` altında değiştirilmeden saklanır; bütünlükleri `scripts/20_verify_raw.py` ile indirme log'larındaki SHA-256 değerlerine karşı kontrol edilir (59 PDF: OK).

- **Mevzuat:** `https://www.mevzuat.gov.tr/mevzuatmetin/{tür}.{tertip}.{numara}.pdf` kalıbıyla indirildi. Kılavuzlar Ticaret Bakanlığı sitesindeki doğrudan adreslerden alındı. İstekler arasında 2 saniye beklendi, gelen dosyanın gerçekten PDF olduğu (`%PDF` başlığı) kontrol edildi. Belge listesi `config.yaml` içindedir.
- **AYM ve HİGM:** Config'te listelenen karar PDF'leri aynı yöntemle indirildi.
- **TBMM:** Kanun teklifleri için güvenilir bir otomatik adres kalıbı bulunamadığından PDF'ler tarayıcıdan elle indirildi. Script yalnızca dosyaların yerinde olduğunu doğrulayıp hash'lerini kaydeder.
- **Yargıtay:** Hugging Face veri seti `datasets` kütüphanesiyle streaming olarak tarandı (tarama tarihi 19.10.2026). **9.820.145** karar tek tek değerlendirildi; her elenen karar için ilk başarısız kontrol neden olarak sayıldı. Kanun numarası (6502 / 4077) yalnızca karar **gövdesinde** arandı, çünkü başlıktaki esas numaraları (ör. `2006/4077 E.`) yanlış pozitif üretiyordu. 50.000 kararda bir checkpoint alındığı için tarama kesildiğinde kaldığı yerden devam edebilir.

| Tarama aşamasında eleme nedeni | Karar |
|---|---|
| too_short (gövde 1.500 karakterden kısa) | 4.202.572 |
| no_consumer_law_in_body (gövdede 6502/4077 yok) | 2.870.102 |
| year_cap_reached (yıl kotası dolu) | 2.726.062 |
| procedural_decision (usul kararı: karar düzeltme, yargı yeri, parasal sınır vb.) | 15.617 |
| no_consumer_topic (tüketici konusu anahtar kelimesi yok) | 2.176 |
| year_out_of_range (2003 öncesi) | 453 |
| credit_card_amnesty_template (2006 kredi kartı yapılandırma şablonu) | 58 |
| **Tutulan** | **3.105** |

Kaynak erişim tarihi: 28.10.2026 (`reports/sources.csv`).

## İşleme adımları

### Erime akışı

**3.164 ham dokümandan extraction sonrası 3.164, temizleme ve filtreleme sonrası 3.101, tekrar ayıklama sonrası 2.803 doküman kaldı.**

| Kaynak | Ham | Extraction başarılı | Filtre sonrası | Exact dup | Near dup | Final |
|---|---|---|---|---|---|---|
| Mevzuat | 33 | 33 | 33 | - | - | 33 |
| TBMM | 6 | 6 | 6 | - | - | 6 |
| AYM | 12 | 12 | 12 | - | - | 12 |
| HİGM | 8 | 8 | 8 | - | - | 8 |
| Yargıtay | 3.105 | 3.105 | 3.042 | 60 | 238 | 2.744 |
| **Toplam** | **3.164** | **3.164** | **3.101** | **60** | **238** | **2.803** |

| Aşama | Çıkarma nedeni | Doküman |
|---|---|---|
| Filtreleme | `ceza_dairesi` (alan dışı) | 43 |
| Filtreleme | `kanun_atfi_yok` (alan dışı) | 20 |
| Tekrar ayıklama | `exact_duplicate` | 60 |
| Tekrar ayıklama | `near_duplicate` | 238 |

### Extraction (`scripts/02_extract.py`)

- **Araç:** pdfplumber (`x_tolerance=1`). Yargıtay kararları zaten metin olarak geldiği için yalnızca `İçtihat Metni` başlığından sonraki karar gövdesi alındı.
- **Başarısız extraction:** 59 PDF'in hepsinden metin çıkarıldı (başarısız: 0); örnek dokümanlar gözle kontrol edildi (bkz. Manuel kalite kontrolü). Yargıtay'da extraction sonrası boş kalan karar olmadı.
- **Taranmış PDF:** Aday listesindeki tek TBMM teklifi (`tbmm_kanun_7061`) taranmış görüntüden oluştuğu (metin katmanı yok) ve OCR akışı kurulmadığı için corpus'a alınmadı; bu belge yukarıdaki sayımlara dahil değildir.
- **TBMM kapak ve imza sayfaları:** Her belgede atlanacak ilk sayfa sayısı `config.yaml`'a yazıldı. Script, "GENEL GEREKÇE" başlığının gerçekte bulunduğu sayfayı bu değerle karşılaştırıp uyuşmazlıkta uyarır.
- **Tablolar:** Çizgisiz tabloların otomatik çözümlenmesi güvenilir bulunmadı. Tablo gibi görünen 22 sayfa (7 belgede, 15'i Satış Sonrası Hizmetler Yönetmeliği'nin ek listesi) `reports/tablo_supheli_sayfalar.csv` dosyasına yazılıp elle incelendi. Bilgi açısından kritik iki tablo elle CSV'ye aktarılıp cümlelere çevrildi: Satış Sonrası Hizmetler Yönetmeliği ek listesi (ürün, kullanım ömrü, azami tamir süresi) ve 6502 sayılı Kanun 77. madde idari para cezaları (2026 yılı tutarları). Kaynak CSV'ler `data/csv/` altındadır.

### Temizleme (`scripts/03_clean.py`)

| Kural | Ne yapar | Neden |
|---|---|---|
| Tekrarlayan satır tespiti | Sayfaların ilk ve son 2 satırında, sayfaların en az yarısında tekrar eden satırları siler | Header ve footer'ı yakalar. Mevzuat, TBMM, AYM ve HİGM'de toplam 694 satır silindi |
| Kısa yalnız satır eşiği | Noktalama içermeyen, 20 karakterden kısa satırları siler; `MADDE n`, `BİRİNCİ BÖLÜM` gibi yapı başlıklarını ve bir `MADDE` satırından hemen önce gelen madde başlıklarını (Tanımlar, Cayma hakkı…) korur | Sayfa numarası ve menü kalıntılarını temizler, kanunun yapısını korur |
| Unicode NFKC | Karakter varyantlarını tek biçime çeker | Aynı kelime farklı kodlamayla yazılmış olabilir |
| Whitespace normalizasyonu | Ardışık boşlukları teke, 3+ satır sonunu 2'ye indirir | PDF sütun hizalaması bozuk boşluk üretir |
| Bozuk kodlama düzeltme | Dokümanda en az 5 tane ð/ý/þ/Ð/Ý/Þ varsa bunları ğ/ı/ş/Ğ/İ/Ş'ye çevirir | Bazı TBMM PDF'leri cp1254 yerine Latin-1 okunmuştu; bu 6 harf Türkçe metinde geçmez |
| TBMM özel kuralları | "Türkiye Büyük Millet Meclisi (S. Sayısı: …)" başlığı, `- 12 -` sayfa numaraları, satır sonu tirelemeleri, "muhalefet şerhim var" notları ve yalnızca unvanlardan oluşan imza satırları silinir | Meclis basma yazısının tekrarlayan biçim öğeleri |
| Mahkeme özel kuralları (Yargıtay, AYM, HİGM) | Harf aralıklı başlıklar (`Y A R G I T A Y K A R A R I`), e-imza notu, yalnız başına duran Esas/Karar No satırları ve unvan satırları silinir | Karar şablonunun bilgi taşımayan başlıkları |
| Yargıtay kaynak kalıntısı | Her kararın başındaki tek tırnak işareti kaldırılır | Hugging Face veri setinin 3.105 kaydının hepsi `"` ile başlıyordu; içerik değil |

**Sayılara dokunulmaz.** Süre, tutar, madde numarası ve tarih hukuki bilginin kendisi olduğu için hiçbir kural rakam silmez.

**Kuralların ölçülmesi** (`scripts/21_check_clean_rules.py`, `reports/clean_rules_check.txt`). İlk sürümdeki üç kural gerçek veride bilgi siliyordu ve düzeltildi:

- "Yargıtay" ile başlayan her satırı silen kural, emsal karar alıntılarını da (84 paragraf, 72 dokümanda) siliyordu. Artık yalnızca bağımsız başlık satırlarını siliyor; düzeltme sonrası bu tür 71 paragraf korunuyor.
- Unvan kelimelerini metnin her yerinden silen TBMM kuralı 11 cümle içi kullanımı ("Kurul, Başkan dâhil en az yedi üyenin…") bozuyordu. Artık yalnızca imza satırlarını siliyor.
- Kısa satır kuralı 33 mevzuat belgesinde 411 madde başlığını siliyordu. Düzeltme sonrası 188 genel madde başlığı korunuyor.

Temizliğin etkisini gösteren 14 öncesi-sonrası örnek `reports/cleaning_before_after.md` dosyasındadır (`scripts/18_before_after.py`, seed 42). Temizlik PDF belgelerde medyan %0,1–6,1 karakter azaltmıştır; hiçbir belgede %7,2'yi aşmamıştır.

### Filtreleme (`scripts/04_filter.py`)

- **too_short:** 200 karakterden kısa metinler. (Yargıtay tarama aşamasında zaten 1.500 karakter alt sınırı uygulanmıştı.)
- **wrong_language:** 500 karakterden uzun olup ilk 2.000 karakterinde hiç Türkçe karakter (ç, ğ, ı, ö, ş, ü) geçmeyen metinler. Bu kurala takılan doküman çıkmadı.
- **out_of_domain (yalnız Yargıtay):** Tarama, "6502" geçen her kararı almıştı; bu, "2015/6502" gibi esas numaralarını ve tüketici hukuku dışı ceza kararlarını da getirdi. İki kural eklendi:
  - `ceza_dairesi` (43 karar): Mahkeme adında "Ceza" geçen kararlar. Tüketici uyuşmazlıkları hukuk dairelerinde görülür.
  - `kanun_atfi_yok` (20 karar): 6502/4077 yalnızca numara olarak geçiyor, "6502 sayılı …" biçiminde bir kanun atfı yok.
- Mevzuat, TBMM, AYM ve HİGM belgeleri tek tek seçildiği için alan dışı filtresine girmez.

### Tekrar ayıklama (`scripts/05_deduplicate.py`)

Yalnızca Yargıtay kararlarına uygulanır; diğer belgeler tek tek seçilmiş özgün metinlerdir.

- **Exact duplicate:** Küçük harfe çevrilmiş ve boşlukları normalleştirilmiş metnin SHA-256 hash'i. 60 karar elendi (ilk görülen tutulur).
- **Near duplicate:** MinHash (5 kelimelik shingle, 128 permütasyon) + LSH ile aday bulma (aday eşiği 0,73), ardından **her aday çift için gerçek Jaccard benzerliği** hesaplanır. Kararlar uzundan kısaya işlenir; bir karar, zaten tutulmuş bir karara Jaccard ≥ 0,83 benziyorsa elenir. 238 karar elendi. Elenen çiftlerin Jaccard değerleri min 0,831, medyan 0,884, maks 0,987.
- **Neden MinHash:** Yargıtay kararları şablonludur. Aynı kararın taraf adı veya tarih farkıyla tekrar yayımlanmış kopyaları hash testinden geçer. MinHash binlerce kararda çiftleri hızlı bulur; gerçek Jaccard doğrulaması da LSH'nin tahmine dayalı yanlış eşleşmelerini önler. İlk sürüm adayları doğrulamadan "yıldız kümeleme" ile eliyordu ve elenen 292 çiftin 85'inin (%29) gerçek Jaccard'ı 0,80'in altındaydı (en düşüğü 0,40); bu çiftler elle incelendiğinde farklı kararlar çıktı. Yöntem bu yüzden değiştirildi.
- **Neden 0,83:** İlk incelemede elle bakılan 30 çiftte farklı karar çiftleri en fazla 0,823, gerçekten aynı karar çiftleri en az 0,834 çıktı; eşik bu ikisinin arasına konuldu. Rehberin örnek eşiği 0,85'tir. Yeniden çalıştırma sonrası `scripts/22_dedup_inceleme.py` ile 30 çift (en düşük benzerlikli 5 sınır çifti + 25 rastgele, seed 42, Jaccard 0,831–0,976) tekrar elle incelendi: **30 çiftin 30'u da kopyadır**; ya aynı karardır ya da aynı gerekçe metniyle verilmiş seri dava kararıdır (yalnız esas/karar numarası, tarih veya taraf/taşınmaz bilgisi farklı). Eşiğe en yakın 5 sınır çifti (Jaccard 0,831–0,834) de bu durumdadır; yani eşiğin hemen üstünde elenen kararlar bile kopyadır (`reports/dedup_inceleme.csv`). Eşiğe duyarlılık:

| Jaccard eşiği | 0,75 | 0,80 | **0,83** | 0,85 | 0,90 | 0,95 |
|---|---|---|---|---|---|---|
| Elenecek yakın kopya | 355 | 290 | **238** | 208 | 126 | 68 |

### Metadata (`scripts/17_enrich_metadata.py`)

`char_count`, `token_count`, `language_detected` (langdetect; uzun metinlerde baş, orta ve sondan alınan üç pencerenin çoğunluk oyu) ve `subtopic` her çalıştırmada yeniden hesaplanır. `title`, `url` ve `publication_year` yalnızca boşsa `reports/pdf_manifest.csv`, indirme log'ları ve `config.yaml`'dan doldurulur; bilgi bulunamazsa alan boş (`null`) bırakılır, değer uydurulmaz.

**Alt konu** anahtar kelime yoğunluğuna dayalı bir heuristiktir (kelime başında eşleşme, metnin ilk 2.000 karakteri çift sayılır, yoğunluk 1,5'in altındaysa `genel_diger`). Kesin etiket değildir. 60 örnek (her alt konudan en az 5) elle kontrol edildi: **48/60 doğru (%80)** (`reports/subtopic_kontrol.csv`). Yanlış etiketlerin 5'i `uyusmazlik_yaptirim` olması gereken kararlardır.

### Chunk (`scripts/09_chunk.py`)

28.000 token'ı aşan 6 doküman mantıksal sınırlardan bölünmüştür: mevzuat ve TBMM'de `MADDE n` sınırları, kararlarda paragraf sınırları. Toplam 19 parça oluştu; en büyük belge `tbmm_kanun_6502_orijinal` (242.848 token) 8 parçaya ayrıldı. Bölme, doküman düzeyindeki train/validation/test ayrımından **sonra** yapıldığı için bir dokümanın parçaları hep aynı kümede kalır (kontrol: farklı kümeye düşen doküman 0). Parçalar `<document_id>_chunk<N>` kimliği taşır. Bu eşik context window sınırına göre konmuştur; final dönemindeki eğitimde sequence length'e göre ayrıca bölünecektir.

## Format

JSONL, her satır bir doküman (ya da chunk). Dosyalar: `data/final/train.jsonl`, `validation.jsonl`, `test.jsonl`.

| Alan | Açıklama |
|---|---|
| `document_id` | Benzersiz kimlik: `mevzuat:<id>`, `tbmm:<id>`, `aym:<id>`, `higm:<id>`, `yargitay:<HF id>`; parçalarda `_chunk<N>` eki |
| `source` | `mevzuat`, `tbmm`, `aym`, `higm`, `yargitay_hf` |
| `document_type` | `yargitay_karari` ya da kaynak adı |
| `title` | Belge adı; Yargıtay için "Yargıtay 3. Hukuk Dairesi, E. 2014/14920, K. 2015/9461, T. 2015-05-26" biçiminde |
| `url` | Kaynak adres |
| `language` / `language_detected` | Atanan dil / langdetect sonucu |
| `publication_year` | Yayın ya da karar yılı (bilinmiyorsa `null`) |
| `subtopic` | Alt konu (heuristik) |
| `char_count`, `token_count` | Karakter ve token sayısı (Qwen2.5 tokenizer, özel token'lar hariç) |
| `court`, `esas_no`, `karar_no`, `karar_tarihi`, `year` | Yalnız Yargıtay kayıtlarında |
| `metadata_version` | `v1.0` |
| `text` | Temizlenmiş metin |

Örnek (metin hariç):

```json
{"document_id": "yargitay:146261400", "source": "yargitay_hf", "court": "3. Hukuk Dairesi",
 "esas_no": "2014/14920", "karar_no": "2015/9461", "karar_tarihi": "2015-05-26", "year": 2015,
 "language": "tr", "language_detected": "tr", "document_type": "yargitay_karari",
 "char_count": 3139, "token_count": 1088, "subtopic": "genel_diger",
 "title": "Yargıtay 3. Hukuk Dairesi, E. 2014/14920, K. 2015/9461, T. 2015-05-26",
 "url": "https://huggingface.co/datasets/mrfg/turkish-court-decisions",
 "publication_year": 2015, "metadata_version": "v1.0"}
```

## İstatistikler

Bütün sayılar `scripts/31_istatistik_raporu.py` ile üretilen `reports/istatistik_raporu.md` dosyasından alınmıştır.

| Ölçüt | Değer |
|---|---|
| Final doküman | 2.803 (chunk dahil 2.816 kayıt) |
| Toplam kelime | 2,36M (2.362.427) |
| Toplam karakter | 19,0M (19.031.927) |
| Toplam token (Qwen/Qwen2.5-7B-Instruct tokenizer) | 6,62M (6.620.191) |
| Kelime başına token | 2,80 |
| Doküman başına token: min / medyan / ortalama / %95 / maks | 499 / 1.515 / 2.362 / 5.583 / 242.848 |
| Kayıt başına token (chunk sonrası): medyan / %95 / maks | 1.520 / 5.693 / 69.284 |
| Türkçe içerik (karakter payı, langdetect) | %100 |

Ortalama ile medyan arasındaki fark birkaç çok uzun belgeden gelir (TBMM gerekçeleri, kanun metinleri, uzun AYM kararları).

**Kaynağa göre token (doküman başına):**

| Kaynak | Doküman | Token | Token % | Medyan | Maks |
|---|---|---|---|---|---|
| Yargıtay | 2.744 | 5.690.397 | %86,0 | 1.486 | 17.220 |
| TBMM | 6 | 359.904 | %5,4 | 20.944 | 242.848 |
| Mevzuat | 33 | 330.272 | %5,0 | 7.689 | 49.041 |
| AYM | 12 | 214.494 | %3,2 | 15.647 | 62.367 |
| HİGM | 8 | 25.124 | %0,4 | 3.062 | 4.189 |

**Alt konu dağılımı (kayıt):** ayıplı mal ve hizmet %31,7; genel / diğer %19,4; finansal hizmetler ve kredi %18,3; uyuşmazlık çözümü ve yaptırım %9,4; konut, paket tur ve devre tatil %8,8; haksız şart ve sözleşme %7,8; mesafeli ve kapıda satış %2,1; reklam ve ticari uygulama %1,3; garanti ve satış sonrası %1,1.

**Yayın / karar yılı (doküman):** 2014 öncesi (4077 sayılı Kanun dönemi) 462 (%16,5); 2014–2019 1.487 (%53,1); 2020 ve sonrası 807 (%28,8); yıl bilgisi yok 47 (%1,7). En eski 2003, en yeni 2026, medyan 2016.

## Veri ayrımı

Doküman düzeyinde %90 train, %5 validation, %5 test (`scripts/06_split.py`, `seed = 42`). Her kaynak kendi içinde ayrı bölünüp sonra birleştirildi; böylece az belgeli kaynakların (TBMM, AYM, HİGM) da validation ve test kümelerinde en az bir temsilcisi var. 300.000 karakterden uzun belgeler doğrudan train'e alındı (yalnızca `tbmm_kanun_6502_orijinal`); aksi hâlde tek bir belge validation kümesinin token'larının %44'ünü oluşturuyordu. Chunk'lar ayrımdan sonra oluşturuldu.

| Küme | Doküman | Token | Token % |
|---|---|---|---|
| train | 2.521 | 5.908.615 | %89,3 |
| validation | 141 | 346.425 | %5,2 |
| test | 141 | 365.151 | %5,5 |

Birden fazla kümeye düşen doküman: **0**. Instruction seti de bu ayrıma bağlıdır: bir örnek, kaynak dokümanı corpus'ta hangi kümedeyse o kümeye girer (bkz. `INSTRUCTION_CARD.md`).

## Lisans, etik ve kişisel veri

- Kullanılan bütün metinler kanun, yönetmelik, tebliğ, resmî kılavuz, mahkeme kararı ve yasama belgesidir. Bu tür resmî metinler Fikir ve Sanat Eserleri Kanunu md. 31 uyarınca telif korumasının dışındadır. Hugging Face veri seti sayfasında lisans CC0-1.0 olarak belirtilmiştir.
- Veri seti akademik amaçla hazırlanmıştır. Kaynak bazlı lisanslar yukarıdaki tablodadır.
- **Kişisel veri:** Hugging Face veri seti kartına göre TCKN, IBAN, kart numarası, telefon ve e-posta `[TCKN]`, `[IBAN]` gibi etiketlerle maskelenmiştir. Kart taraf adlarından söz etmez; ancak Yargıtay kararlarında taraf adları metinde `...` ile anonimleştirilmiş olarak gelir. `scripts/19_pii_scan.py` corpus (2.816 kayıt) ve ham instruction dosyalarında (3.476 örnek) e-posta, cep telefonu, kontrol basamağı doğrulanmış TCKN ve IBAN aradı. TCKN ve IBAN bulunmadı. İlk taramada 7 telefon ve 4 e-posta eşleşmesi çıktı ve tek tek incelendi: biri gerçek bir telefon numarası, biri banka hesap numarasıydı; ikisi `scripts/27_mask_pii.py` ile `[TELEFON]` / `[HESAP_NO]` olarak maskelendi. Maskeleme sonrası tekrar taramada 9 eşleşme kaldı (5 telefon, 4 e-posta). Bunların 5'i ürün stok numarası, 4'ü kullanıcı adı kısmı noktalarla maskelenmiş internet sitesi ve KEP adresidir; gerçek kişisel veri içermiyorlar. Regex ile isim tespiti yapılamadığından 30 rastgele Yargıtay kararı elle okundu; **hiçbirinde gerçek kişi adı bulunmadı** (`reports/pii_isim_kontrol.csv`).

## Manuel kalite kontrolü

`scripts/29_corpus_kalite_ornek.py` ile sabit seed'li 150 doküman örneklendi (her kaynaktan en az 10; HİGM'de 8 ve TBMM'de 6 belgenin tamamı). Her dokümanın başı, ortası ve sonu okundu. Sonuçlar düzeltmelerden önceki ilk ölçümdür.

| Kontrol | Başarılı | Oran |
|---|---|---|
| Okunabilir metin | 150/150 | %100,0 |
| Doğru domain | 140/150 | %93,3 |
| Header/footer temiz | 140/150 | %93,3 |
| Metadata doğru (katı) | 123/150 | %82,0 |
| Metadata doğru (eksik yıl tolere edilerek) | 140/150 | %93,3 |

Gevşek ölçümde mevzuat ve HİGM belgelerinde eksik yayın yılı hata sayılmadı. Hata olarak kalanlar: 6 TBMM belgesi (`url` de eksik), alt konusu yanlış olan 1 HİGM ve 1 mevzuat belgesi, tarihi / yılı metinle uyuşmayan 2 Yargıtay kararı. Domain hataları: Yargıtay 5, AYM 3, TBMM 2. Header/footer hataları: 8 HİGM şablon alanı, 1 TBMM kapak yazısı, 1 Yargıtay anonimleştirme maskesi. Metadata hatalarının 25'i eksik `publication_year`'dır.

## Bilinen problemler

- **Kaynak dengesizliği:** Dokümanların %97,9'u Yargıtay kararıdır (gerekçesi yukarıda).
- **Eksik yayın yılı:** Mevzuat, HİGM ve TBMM belgelerinin (47 doküman, %1,7) hiçbirinde `publication_year` yok; script yılı yalnızca karar tarihinden çıkarabiliyor. Elle kalite kontrolündeki 27 metadata hatasının 25'i budur. TBMM belgelerinde `url` de boştur (elle indirildikleri için).
- **`document_type` kaba:** Yargıtay dışı belgelerde tür, kaynak adıyla aynıdır (kanun / yönetmelik / tebliğ / kılavuz ayrımı yok).
- **2014 öncesi kararlar:** 462 doküman (%16,5), 2014'te yürürlükten kalkan 4077 sayılı Kanun dönemine aittir. Kanun dilini ve içtihat gelişimini taşıdıkları için CPT corpus'unda tutuldular. Güncel olmayan hüküm öğretmemesi için instruction üretiminde kullanılmadılar.
- **Alt konu etiketleri** heuristiktir (elle kontrolde %80 doğru). En sık hata, hakem heyeti ve dava sürecini anlatan kararların `ayipli_mal_hizmet` olarak etiketlenmesidir. Mesafeli satış (%2,1), reklam (%1,3) ve garanti (%1,1) zayıf temsil edilen alt konulardır; `genel_diger` %19,4'tür.
- **Alan dışı içerik kalıntısı:** Filtreler 63 kararı alan dışı diye eledi, ama elle kontrolde 150 dokümandan 10'u (%6,7) hâlâ alan dışı çıktı: 115 Yargıtay kararından 5'i (%4,3; ör. tacirler arası haksız rekabet davaları), 10 AYM kararından 3'ü, 6 TBMM belgesinden 2'si.
- **Header/footer kalıntısı:** Elle kontrolde 150 dokümanın 10'unda (%6,7) temizlenmemiş kalıntı bulundu. 8'i HİGM belgelerinin tamamında görülen boş şablon alanlarıdır (kurumun belge şablonundaki doldurulmamış başlık alanları); kalan 2'si bir TBMM kapak yazısı ve bir Yargıtay anonimleştirme maskesi kalıntısıdır.
- **TBMM metin kalitesi:** TBMM PDF'lerinin metin katmanında hafif OCR hataları ve boşluk bozuklukları var (örneklenen 6 belgenin 5'inde). Metin okunabilir, ama kelime içi bölünmeler görülüyor.
- **Tablolar:** Otomatik çıkarılan tablolarda sütun yapısı kaybolmuştur. İki kritik tablo elle CSV'ye aktarıldı; bu iki tablo metni bu yüzden kaynak PDF'ten değil elle girilmiş veriden gelir.
- **Taranmış belge:** Aday listesindeki tek TBMM teklifi (`tbmm_kanun_7061`) taranmış PDF olduğu ve OCR akışı kurulmadığı için corpus'a alınmadı; sayımlara dahil değildir.
- **Dedup kapsamı:** Tekrar ayıklama yalnızca Yargıtay içinde yapıldı; farklı kaynaklardaki içerikler, birbirini tekrar etmekten ziyade farklı veya tamamlayıcı bilgiler içerebileceğinden ayrı ayrı korundu.

## Sınırlılıklar

Bu veri seti hukuki tavsiye aracı değildir; üzerinde eğitilen model avukat ya da resmî makam yerine geçmez. Mevzuat metinleri indirildikleri tarihteki (Ekim 2026) hâlidir; kanunlar değiştikçe güncellenmesi gerekir. Geçmiş mevzuat sürümleri (yürürlük tarihi aralıkları) bu sürümde yoktur. Yalnızca Türk hukuku ve Türkçe metin içerir. Yargıtay kararları Hugging Face veri setinin kapsadığı kararlarla sınırlıdır ve yıl kotası nedeniyle 2014 öncesi kararlar yıl başına 60 ile sınırlanmıştır.

## Yeniden üretim

```
pip install -r requirements.txt
python scripts/01_download.py all
python scripts/02_extract.py all
python scripts/03_clean.py all
python scripts/04_filter.py all
python scripts/05_deduplicate.py
python scripts/06_split.py --seed 42
python scripts/09_chunk.py --esik 28000
python scripts/27_mask_pii.py --apply
python scripts/17_enrich_metadata.py --tokenizer Qwen/Qwen2.5-7B-Instruct --apply
python scripts/31_istatistik_raporu.py --tokenizer-etiketi "Qwen/Qwen2.5-7B-Instruct"
```

Kontrol ve rapor script'leri: `07_token_count.py`, `08_token_report.py` (token dağılımı ve eşiği aşan belgeler), `18_before_after.py`, `19_pii_scan.py`, `20_verify_raw.py`, `21_check_clean_rules.py`, `22_dedup_inceleme.py`, `29_corpus_kalite_ornek.py`. Eşikler ve yollar `config.yaml` ile script argümanlarındadır. Büyük veri dosyaları depoya konmaz.

## Pipeline kronolojisi

Log dosyalarındaki tarihlere göre:

- 19.10.2026: Yargıtay taraması tamamlandı (9.820.145 karar → 3.105).
- 22.10.2026: Mevzuat listesi Ticaret Bakanlığı sayfasından çıkarıldı; instruction üretimi başladı.
- 28.10.2026: Kaynak tablosu ve indirmeler doğrulandı.
- 08.11.2026: Split, token sayımı ve chunk son hâlini aldı.
- 11.11.2026: Metadata zenginleştirme, kişisel veri maskeleme ve istatistik raporu. **v1.0, vize teslimi.**

## Hazırlayan

Mustafa Enes Koçaslan. Danışman: Doç. Dr. Asım Sinan Yüksel.