# İstatistik Raporu: Domain Corpus v1.0 ve Instruction Dataset v1.0

> `scripts/31_istatistik_raporu.py` ile 2026-11-11 17:45 tarihinde üretildi. **Elle düzenlemeyin**; veri değişince script'i yeniden çalıştırın.

## 1. Özet

| Özellik | Değer |
|---|---|
| Veri kaynağı sayısı | 5 |
| Ham doküman | 3.164 |
| Extraction başarılı | 3.164 |
| Extraction başarısız | 0 |
| Filtering sonrası | 3.101 |
| Exact duplicate (elenen) | 60 |
| Near duplicate (elenen) | 238 |
| Final doküman | 2.803 |
| Final kayıt (chunk dahil) | 2.816 |
| Toplam kelime | 2,4M (2.362.427) |
| Toplam karakter | 19,0M (19.031.927) |
| Toplam token (token_count alanı) | 6,6M (6.620.191) |
| Türkçe içerik (karakter payı) | %100,0 |
| Manuel kontrol örneği (corpus) | 150 |
| Manuel kalite başarısı (corpus, tüm kontroller E) | %76,0 |
| Instruction örneği (final) | 3.278 |
| Instruction kontrol örneği | 180 |
| Instruction kalite başarısı (tüm kontroller E) | %73,9 |

Not: Ham → filtering aşamaları Yargıtay için alan taraması **sonrası** tutulan kararlardan başlar (tarama ayrıca Bölüm 2.1'de). Exact/near duplicate yalnızca Yargıtay kararlarına uygulanmıştır; mevzuat, TBMM, AYM ve HİGM belgeleri tek tek seçildiği için tekrar ayıklamaya girmez.

## 2. Verinin aşamalar boyunca azalması (erime akışı)

**3.164 ham dokümandan extraction sonrası 3.164, temizleme ve filtreleme sonrası 3.101, tekrar ayıklama sonrası 2.803 doküman kaldı.** Final corpus'ta 2.803 benzersiz doküman (2.816 kayıt, chunk dahil) var.

| Kaynak | Ham | Extraction OK | Temizlik sonrası | Filtre sonrası | Exact dup | Near dup | Pipeline sonu | Final corpus (benzersiz) |
|---|---|---|---|---|---|---|---|---|
| mevzuat | 33 | 33 | 33 | 33 | - | - | 33 | 33 |
| tbmm | 6 | 6 | 6 | 6 | - | - | 6 | 6 |
| aym | 12 | 12 | 12 | 12 | - | - | 12 | 12 |
| higm | 8 | 8 | 8 | 8 | - | - | 8 | 8 |
| yargitay | 3.105 | 3.105 | 3.105 | 3.042 | 60 | 238 | 2.744 | 2.744 |

### 2.1 Yargıtay alan taraması (ham veri öncesi)

Hugging Face veri setinde 9.820.145 karar tarandı, 3.105 karar tüketici hukuku kriterlerini geçip ham veri olarak indirildi. Parametreler: `{"min_year": 2003, "cutoff_year": 2014, "limit_new": 3000, "limit_old": 60, "min_body_chars": 1500}`

| Neden | Karar |
|---|---|
| too_short | 4.202.572 |
| no_consumer_law_in_body | 2.870.102 |
| year_cap_reached | 2.726.062 |
| procedural_decision | 15.617 |
| kept | 3.105 |
| no_consumer_topic | 2.176 |
| year_out_of_range | 453 |
| credit_card_amnesty_template | 58 |

Yıla göre tutulan karar: 2003: 2, 2004: 1, 2005: 4, 2006: 60, 2007: 60, 2008: 60, 2009: 60, 2010: 60, 2011: 60, 2012: 60, 2013: 60, 2014: 509, 2015: 642, 2016: 370, 2017: 103, 2018: 102, 2019: 69, 2020: 50, 2021: 91, 2022: 92, 2023: 227, 2024: 190, 2025: 160, 2026: 13

## 3. Elenme nedenleri (ham veriden sonra)

| Aşama | Neden | Doküman |
|---|---|---|
| tekrar_ayiklama | near_duplicate | 238 |
| tekrar_ayiklama | exact_duplicate | 60 |
| filtreleme | ceza_dairesi | 43 |
| filtreleme | kanun_atfi_yok | 20 |

Tekrar ayıklama yöntemi: MinHash(5-kelime shingle, 128 perm, seed=1) + LSH aday + gerçek Jaccard doğrulama, uzundan kısaya; Jaccard eşiği 0.83, LSH aday eşiği 0.73.
 Elenen yakın kopyaların Jaccard değerleri: min 0.831, medyan 0.884, maks 0.987.


Eşik duyarlılığı (22_dedup_inceleme.py):

| Jaccard eşiği | Elenecek yakın kopya |
|---|---|
| 0.75 | 355 |
| 0.8 | 290 |
| 0.83 | 238 |
| 0.85 | 208 |
| 0.9 | 126 |
| 0.95 | 68 |

Elle incelenen yakın kopya çifti: 30; gerçekten aynı (E): 30, farklı (H): 0, boş: 0.

## 4. Doküman uzunluğu dağılımı

**Benzersiz doküman bazında** (chunk'lar birleştirilmiş):

| Ölçü | Min | Medyan | Ortalama | 95. yüzdelik | Maks |
|---|---|---|---|---|---|
| Karakter | 1.480 | 4.367 | 6.790 | 16.017 | 713.626 |
| Kelime | 177 | 539 | 843 | 1.994 | 89.450 |
| Token | 499 | 1.515 | 2.362 | 5.583 | 242.848 |

**Kayıt bazında** (chunk'lanmış hâl, eğitime giren birim):

| Ölçü | Min | Medyan | Ortalama | 95. yüzdelik | Maks |
|---|---|---|---|---|---|
| Karakter | 1.480 | 4.400 | 6.758 | 16.358 | 209.029 |
| Token | 499 | 1.520 | 2.351 | 5.693 | 69.284 |

**Kaynağa göre token (doküman bazında):**

| Kaynak | Min | Medyan | Ortalama | 95. yüzdelik | Maks |
|---|---|---|---|---|---|
| mevzuat | 871 | 7.689 | 10.008 | 20.144 | 49.041 |
| tbmm | 10.741 | 20.944 | 59.984 | 193.990 | 242.848 |
| aym | 2.515 | 15.647 | 17.874 | 44.080 | 62.367 |
| higm | 1.981 | 3.062 | 3.140 | 4.131 | 4.189 |
| yargitay | 499 | 1.486 | 2.074 | 5.190 | 17.220 |

Chunk'a bölünen doküman: 6 (toplam 19 parça).

## 5. Dil dağılımı (`language_detected`)

| Dil | Kayıt | Kayıt % | Karakter | Karakter % |
|---|---|---|---|---|
| tr | 2.816 | %100,0 | 19.031.927 | %100,0 |

## 6. Kaynak dağılımı

**Kaynak tablosu (`reports/sources.csv`):**

| source_name | type | language | document_count | license | notes |
|---|---|---|---|---|---|
| mevzuat | PDF | tr | 33 | resmî mevzuat ve kamu yayını; lisans DOĞRULANDI (FSEK Md. 31) | 6502 sayılı Kanun, ikincil mevzuat ve Ticaret Bakanlığı kılavuzları (tuketici.ticaret.gov.tr); liste Ticaret Bakanlığı sayfasından alındı; kanunun kendisi, uygulama yönetmelikleri ve idari rehberlik için birincil kaynak olduğundan alındı |
| yargitay_hf | JSONL | tr | 3105 | CC0-1.0 (HF dataset sayfasında belirtilmiş); kararlar FSEK Md. 31 kapsamında | 9.820.145 kayıt tarandı; 6502/4077 atıflı tüketici kararları alan filtresiyle 3105'e indirildi (filtre+dedup sonrası corpus'ta 2744); TCKN, IBAN, kart no, telefon ve e-posta dataset açıklamasına göre maskeli; kanunun uygulanışını ve içtihadı göstermek için alındı |
| aym_norm_denetimi | PDF | tr | 12 | mahkeme kararı; lisans DOĞRULANDI (FSEK Md. 31) | 6502 sayılı Kanun'a ilişkin AYM norm denetimi kararları; kanunun anayasaya uygunluğuna dair gerekçeler için alındı |
| higm_adalet_gov_tr | PDF | tr | 8 | mahkeme kararı; lisans DOĞRULANDI (FSEK Md. 31) | Adalet Bakanlığı HİGM tarafından küratörlüğü yapılan, tüketici hakem heyeti konulu kanun yararına bozma kararları; uygulamadaki yorum farklarını göstermek için alındı |
| tbmm | PDF | tr | 6 | resmî yasama belgesi; lisans DOĞRULANDI (FSEK Md. 31) | 6502 sayılı Kanun'un tasarısı ve sonraki değişiklik kanunlarının teklif metni/gerekçesi; maddelerin amacı ve yasa koyucu iradesi için alındı |

**Final corpus'ta:**

| Kaynak | Doküman | Doküman % | Karakter % | Token | Token % |
|---|---|---|---|---|---|
| yargitay | 2.744 | %97,9 | %86,1 | 5.690.397 | %86,0 |
| mevzuat | 33 | %1,2 | %4,9 | 330.272 | %5,0 |
| aym | 12 | %0,4 | %3,1 | 214.494 | %3,2 |
| higm | 8 | %0,3 | %0,4 | 25.124 | %0,4 |
| tbmm | 6 | %0,2 | %5,5 | 359.904 | %5,4 |

**Not:** `yargitay` dokümanların %97,9'ini oluşturuyor; bu yoğunluğun gerekçesi DATASET_CARD.md'de (Kaynak dengesizliği ve gerekçesi) verilmiştir.

## 7. Alt konu dağılımı (`subtopic`, anahtar kelime heuristiği)

| Alt konu | Kayıt | Kayıt % | Karakter % | Token % |
|---|---|---|---|---|
| ayipli_mal_hizmet | 893 | %31,7 | %31,5 | %31,3 |
| genel_diger | 547 | %19,4 | %19,6 | %19,6 |
| finansal_kredi | 516 | %18,3 | %17,6 | %17,5 |
| uyusmazlik_yaptirim | 264 | %9,4 | %6,6 | %6,7 |
| konut_paket_tur_devre | 248 | %8,8 | %9,9 | %10,1 |
| haksiz_sart_sozlesme | 220 | %7,8 | %7,0 | %6,9 |
| mesafeli_kapida_satis | 60 | %2,1 | %2,7 | %2,7 |
| reklam_ticari_uygulama | 36 | %1,3 | %3,9 | %3,9 |
| garanti_satis_sonrasi | 32 | %1,1 | %1,2 | %1,2 |

**Alt konu × kaynak (kayıt):**

| Alt konu | mevzuat | tbmm | aym | higm | yargitay |
|---|---|---|---|---|---|
| ayipli_mal_hizmet | 0 | 1 | 0 | 1 | 891 |
| genel_diger | 9 | 2 | 6 | 0 | 530 |
| finansal_kredi | 5 | 4 | 0 | 0 | 507 |
| uyusmazlik_yaptirim | 2 | 1 | 4 | 4 | 253 |
| konut_paket_tur_devre | 2 | 1 | 0 | 0 | 245 |
| haksiz_sart_sozlesme | 2 | 0 | 0 | 2 | 216 |
| mesafeli_kapida_satis | 5 | 1 | 4 | 1 | 49 |
| reklam_ticari_uygulama | 6 | 4 | 2 | 0 | 24 |
| garanti_satis_sonrasi | 3 | 0 | 0 | 0 | 29 |

Elle kontrol (`subtopic_kontrol.csv`): 60 örnekten doğru (E) 48, yanlış (H) 12, boş 0 → doğruluk %80,0.

## 8. Belge türü, yayın yılı ve metadata doluluğu

| document_type | Doküman | % |
|---|---|---|
| yargitay_karari | 2.744 | %97,9 |
| mevzuat | 33 | %1,2 |
| aym | 12 | %0,4 |
| higm | 8 | %0,3 |
| tbmm | 6 | %0,2 |

**Yayın / karar yılı:**

| Dönem | Doküman | % |
|---|---|---|
| 2014 öncesi (4077 dönemi) | 462 | %16,5 |
| 2014–2019 | 1.487 | %53,1 |
| 2020 ve sonrası | 807 | %28,8 |
| yıl yok | 47 | %1,7 |

En eski 2003, en yeni 2026, medyan 2016.

**Metadata doluluğu (kaynağa göre, doküman bazında):**

| Kaynak | Doküman | title | url | publication_year |
|---|---|---|---|---|
| mevzuat | 33 | %100 | %100 | %0 |
| tbmm | 6 | %100 | %0 | %0 |
| aym | 12 | %100 | %100 | %100 |
| higm | 8 | %100 | %100 | %0 |
| yargitay | 2.744 | %100 | %100 | %100 |

## 9. Train / validation / test (corpus)

| Küme | Doküman | Doküman % | Kayıt | Token | Token % |
|---|---|---|---|---|---|
| train | 2.521 | %89,9 | 2.534 | 5.908.615 | %89,3 |
| validation | 141 | %5,0 | 141 | 346.425 | %5,2 |
| test | 141 | %5,0 | 141 | 365.151 | %5,5 |

**Kaynağa göre (doküman):**

| Kaynak | train | validation | test |
|---|---|---|---|
| mevzuat | 31 | 1 | 1 |
| tbmm | 4 | 1 | 1 |
| aym | 10 | 1 | 1 |
| higm | 6 | 1 | 1 |
| yargitay | 2.470 | 137 | 137 |

Birden fazla kümeye düşen doküman (chunk'ları ayrı kümelerde): **0** (sıfır olmalı).

300.000 karakterden uzun olduğu için zorunlu train'e alınan doküman: `tbmm:tbmm_kanun_6502_orijinal`.

## 10. Instruction Dataset

| Özellik | Değer |
|---|---|
| Ham üretim (data/instruction/raw_*.jsonl) | 3.476 |
| 26_remove_suspicious ile çıkarılan (atıf doğrulanamadı) | 35 |
| 28_build otomatik elenen | 198 |
| Final örnek | 3.278 |
| Farklı kaynak doküman | 1.120 |
| Kaynağı boş örnek | 0 |
| verified = true | 133 (%4,1) |

Not: `raw_*.jsonl` 26_remove_suspicious --apply sonrası hâlidir; o adımda çıkarılanlar ham sayıya dahil değildir.

**Otomatik elenme nedenleri (28):** baglam_destek_dusuk: 95, elle_kontrol_hatali: 47, kaynak_destek_dusuk: 41, baglam_sayi_yok: 13, talimat_kaynak_tekrar: 2

### 10.1 Görev türü dağılımı

| Görev türü | Ham | Final | % | train | validation | test |
|---|---|---|---|---|---|---|
| durum_hak_cozum | 973 | 962 | %29,3 | 859 | 43 | 60 |
| sure_sayi_kosul | 517 | 510 | %15,6 | 453 | 25 | 32 |
| tanim_aciklama | 532 | 427 | %13,0 | 376 | 21 | 30 |
| surec_adim | 400 | 386 | %11,8 | 341 | 19 | 26 |
| karar_ozet | 350 | 347 | %10,6 | 312 | 18 | 17 |
| karsilastirma | 306 | 255 | %7,8 | 224 | 14 | 17 |
| kapsam_disi | 200 | 200 | %6,1 | 188 | 5 | 7 |
| senaryo_analiz | 198 | 191 | %5,8 | 180 | 4 | 7 |

### 10.2 Üretim yöntemi, doğrulama ve bayraklar

- Üretim yöntemi: `llm_destekli_google_gemini-3.5-flash-lite`: 3.278
- Atıf kontrolü (25_verify_citations): alinti_yok: 3.252, dogrulandi: 26
- Talimatına kaynak metin eklenen (bağlamlı) örnek: 1.461 (%44,6)
- Yumuşak bayraklar: baglam_bagimli: 1.461, yalin_sayi_cevap: 375, meta_talimat: 116, cok_kisa_cevap: 91
- Kaynağı dedup temsilcisine eşlenen (24_remap): 40

### 10.3 Uzunluklar

| Ölçü | Min | Medyan | Ortalama | 95. yüzdelik | Maks |
|---|---|---|---|---|---|
| Talimat (bağlamsız, kelime) | 1 | 17 | 27 | 78 | 129 |
| Talimat (modele giden, kelime) | 3 | 76 | 204 | 561 | 811 |
| Cevap (kelime) | 1 | 62 | 74 | 187 | 353 |
| Örnek toplam token | 18 | 598 | 773 | 1.873 | 2.455 |

**Görev türüne göre cevap uzunluğu (kelime, medyan / maks):** durum_hak_cozum: 109 / 327, sure_sayi_kosul: 2 / 17, tanim_aciklama: 43 / 76, surec_adim: 72 / 131, karar_ozet: 47 / 81, karsilastirma: 63 / 127, kapsam_disi: 55 / 87, senaryo_analiz: 189 / 353

**Görev türü × kaynak türü (örnek):**

| Görev türü | aym | higm | mevzuat | tbmm | yargitay |
|---|---|---|---|---|---|
| durum_hak_cozum | 3 | 1 | 17 | 6 | 935 |
| sure_sayi_kosul | 2 | 1 | 10 | 5 | 492 |
| tanim_aciklama | 0 | 0 | 12 | 5 | 410 |
| surec_adim | 1 | 1 | 8 | 3 | 373 |
| karar_ozet | 5 | 1 | 2 | 0 | 339 |
| karsilastirma | 1 | 0 | 8 | 1 | 245 |
| kapsam_disi | 0 | 1 | 3 | 0 | 196 |
| senaryo_analiz | 0 | 1 | 4 | 1 | 185 |

Kaynak doküman başına örnek: medyan 2, maks 14.
 Kaynak türüne göre örnek: yargitay: 2.979, mevzuat: 61, tbmm: 21, aym: 12, higm: 5 (kapsam_disi hariç).

### 10.4 Bölme ve sızıntı kontrolü

| Küme | Örnek | % | Dosyadaki satır |
|---|---|---|---|
| train | 2.933 | %89,5 | 2.933 |
| validation | 149 | %4,5 | 149 |
| test | 196 | %6,0 | 196 |

| Kontrol | Sonuç | Beklenen |
|---|---|---|
| Birden fazla kümeye düşen kaynak doküman | 0 | 0 |
| Corpus bölmesiyle uyuşmayan örnek (kapsam_disi hariç) | 0 | 0 |
| Tekrarlı örnek kimliği | 0 | 0 |
| instruction_{split}.jsonl ile split alanı uyuşmayan küme | 0 | 0 |

Not: 200 kapsam_disi örneğinin kaynak dokümanı içeriksel değildir (üretimde metin verilmedi); bölmeleri kayıttaki source_document'a göre yapılmıştır.

## 11. Elle kalite kontrolü özeti

### Corpus (`reports/corpus_kalite_ornek.csv`)

Örneklenen 150, elle incelenen 150.

| Kontrol | Başarılı | Oran |
|---|---|---|
| okunabilir | 150/150 | %100,0 |
| domain | 140/150 | %93,3 |
| header_temiz | 140/150 | %93,3 |
| metadata | 123/150 | %82,0 |
| **Tüm kontrollerden geçen (örnek bazında)** | 114/150 | %76,0 |

**Kaynak bazında:**

| Kaynak | n | okunabilir | domain | header_temiz | metadata |
|---|---|---|---|---|---|
| aym | 10 | 10/10 | 7/10 | 10/10 | 10/10 |
| higm | 8 | 8/8 | 8/8 | 0/8 | 0/8 |
| mevzuat | 11 | 11/11 | 11/11 | 11/11 | 0/11 |
| tbmm | 6 | 6/6 | 4/6 | 5/6 | 0/6 |
| yargitay_hf | 115 | 115/115 | 110/115 | 114/115 | 113/115 |

**Hata türleri:** yil_eksik: 25, alan_disi: 10, bos_sablon_alani: 8, url_eksik: 6, ocr_hafif: 5, maske_tarih_madde: 4, subtopic_hatali: 3, metin_sonu_artifact: 2, kapak_yazisi: 1, ocr_bosluk: 1, tarih_uyumsuz: 1, anonim_maske: 1, yil_uyumsuz: 1

### Instruction (`reports/instruction_kalite_ornek.csv`)

Örneklenen 180, elle incelenen 180.

| Kontrol | Başarılı | Oran |
|---|---|---|
| talimat_anlasilir | 173/180 | %96,1 |
| cevap_karsiliyor | 163/180 | %90,6 |
| kaynakla_tutarli | 126/157 | %80,3 |
| tur_dogru | 171/180 | %95,0 |
| dil_uygun | 169/180 | %93,9 |
| **Tüm kontrollerden geçen (örnek bazında)** | 133/180 | %73,9 |

**Görev türü bazında:**

| Görev türü | n | talimat_anlasilir | cevap_karsiliyor | kaynakla_tutarli | tur_dogru | dil_uygun |
|---|---|---|---|---|---|---|
| durum_hak_cozum | 26 | 24/26 | 21/26 | 20/26 | 26/26 | 19/26 |
| kapsam_disi | 23 | 23/23 | 23/23 | - | 23/23 | 23/23 |
| karar_ozet | 18 | 18/18 | 17/18 | 18/18 | 17/18 | 17/18 |
| karsilastirma | 13 | 13/13 | 13/13 | 11/13 | 13/13 | 12/13 |
| senaryo_analiz | 18 | 14/18 | 14/18 | 14/18 | 18/18 | 17/18 |
| sure_sayi_kosul | 43 | 42/43 | 43/43 | 43/43 | 43/43 | 42/43 |
| surec_adim | 17 | 17/17 | 16/17 | 10/17 | 17/17 | 17/17 |
| tanim_aciklama | 22 | 22/22 | 16/22 | 10/22 | 14/22 | 22/22 |

**Hata türleri:** kaynakla_celisiyor: 31, talimati_karsilamiyor: 17, bozuk_dil: 11, yanlis_tur: 9, belirsiz_talimat: 7

## 12. Diğer otomatik kontroller

- Ham dosya bütünlüğü (20_verify_raw): OK: 59
- Kişisel veri taraması (19_pii_scan; e-posta, cep telefonu, TCKN, IBAN):

| Küme | Taranan kayıt | Eşleşme |
|---|---|---|
| corpus:test | 141 | yok |
| corpus:train | 2.534 | telefon 5, e-posta 4 |
| corpus:validation | 141 | yok |
| instruction:raw_durum_hak_cozum | 973 | yok |
| instruction:raw_kapsam_disi | 200 | yok |
| instruction:raw_karar_ozet | 350 | yok |
| instruction:raw_karsilastirma | 306 | yok |
| instruction:raw_senaryo_analiz | 198 | yok |
| instruction:raw_sure_sayi_kosul | 517 | yok |
| instruction:raw_surec_adim | 400 | yok |
| instruction:raw_tanim_aciklama | 532 | yok |

- Yargıtay isim kontrolü (elle): 30 kararda gerçek isim var (E) 0, yok (H) 30, boş 0
- Tablo şüpheli sayfa (02_extract): 22 sayfa, 7 belgede
- Boş metinli corpus kaydı: 0; ilk 400 karakterinde 3+ bozuk kodlama harfi olan kayıt: 0
- Tekrarlı document_id (kayıt düzeyinde): 0

## Uyarılar

Uyarı yok.
