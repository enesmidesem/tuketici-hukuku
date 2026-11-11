# Kalite Kontrol Raporu: Domain Corpus v1.0 ve Instruction Dataset v1.0

Bu rapor, otomatik pipeline'dan sonra iki veri setinden rastgele seçilen örneklerin elle incelenmesinin sonuçlarını ve otomatik kontrolleri özetler. İncelemeyi Mustafa Enes Koçaslan yaptı. Örnek bazındaki işaretler şu dosyalardadır:

- `reports/corpus_kalite_ornek.csv` (corpus, 150 doküman)
- `reports/instruction_kalite_ornek.csv` (instruction, 180 örnek)
- `reports/subtopic_kontrol.csv` (alt konu etiketi, 60 doküman)
- `reports/dedup_inceleme.csv` (yakın kopya çiftleri)
- `reports/pii_isim_kontrol.csv` (Yargıtay kararlarında isim kontrolü, 30 karar)

Önce hatalar kaydedildi, sonra düzeltildi: aşağıdaki oranlar **ilk ölçümdür**. Oranlar `scripts/31_istatistik_raporu.py` tarafından bu CSV'lerden hesaplanır (`reports/istatistik_raporu.md`, bölüm 11).

## 1. Domain Corpus

### 1.1 Örnekleme

`scripts/29_corpus_kalite_ornek.py` ile doküman düzeyinde 150 doküman seçildi (seed 42). Küçük kaynakların da ölçülebilmesi için her kaynaktan en az 10 doküman (TBMM ve HİGM'de bütün belgeler) alındı, kalan kısım tüm havuzdan rastgele tamamlandı. Her doküman için başından 500, ortasından 500 ve sonundan 300 karakter okundu; gerektiğinde dokümanın tamamı açıldı.

| Kaynak | Örnek | Corpus'taki doküman |
|---|---|---|
| Yargıtay | 115 | 2.744 |
| Mevzuat | 11 | 33 |
| AYM | 10 | 12 |
| HİGM | 8 | 8 |
| TBMM | 6 | 6 |
| **Toplam** | **150** | **2.803** |

Örneklemin kümelere dağılımı: train 132, validation 12, test 6. Küçük kaynaklar bilerek fazla temsil edildi. Bu yüzden genel oranlar corpus'un tamamına doğrudan genellenemez; corpus'un %97,9'unu temsil eden asıl gösterge Yargıtay alt kümesidir (aşağıda ayrıca verildi).

### 1.2 Kontroller ve sonuçlar

| Kontrol | Soru | Başarılı | Oran |
|---|---|---|---|
| Okunabilir metin | Metin okunabiliyor mu, extraction doğru çalışmış mı, bozuk karakter var mı? | 150 / 150 | %100,0 |
| Doğru domain | Doküman tüketici hukuku kapsamında mı? | 140 / 150 | %93,3 |
| Header / footer temiz | Sayfa başlığı, alt bilgi, şablon kalıntısı yok mu? | 140 / 150 | %93,3 |
| Metadata doğru | `title`, `url`, `publication_year`, `subtopic` doğru ve dolu mu? | 123 / 150 | %82,0 |
| Metadata doğru (eksik yıl tolere edilerek) | Mevzuat ve HİGM'de eksik yayın yılı hata sayılmadan | 140 / 150 | %93,3 |
| **Dört kontrolün hepsinden geçen** | | **114 / 150** | **%76,0** |

**Kaynak bazında:**

| Kaynak | n | Okunabilir | Domain | Header temiz | Metadata | Hepsinden geçen |
|---|---|---|---|---|---|---|
| Yargıtay | 115 | 115 | 110 | 114 | 113 | **107 (%93,0)** |
| AYM | 10 | 10 | 7 | 10 | 10 | 7 |
| Mevzuat | 11 | 11 | 11 | 11 | 0 | 0 |
| HİGM | 8 | 8 | 8 | 0 | 0 | 0 |
| TBMM | 6 | 6 | 4 | 5 | 0 | 0 |

Genel oranı (%76) aşağı çeken, Yargıtay dışındaki 35 belgedir. Bu belgelerin hepsi metadata kontrolünden kalıyor, çünkü yayın yılı bilgileri yok. Corpus'un %97,9'unu oluşturan Yargıtay kararlarında dört kontrolün hepsinden geçme oranı %93,0'tır.

### 1.3 Hata türleri

| Hata türü | Doküman | Nerede | Açıklama |
|---|---|---|---|
| `yil_eksik` | 25 | Mevzuat 11, HİGM 8, TBMM 6 | `publication_year` boş |
| `alan_disi` | 10 | Yargıtay 5, AYM 3, TBMM 2 | Tüketici hukuku kapsamı dışında |
| `bos_sablon_alani` | 8 | HİGM 8 | Kurum şablonunda doldurulmamış başlık alanları metinde kalmış |
| `url_eksik` | 6 | TBMM 6 | Elle indirilen belgelerde `url` yok |
| `ocr_hafif` | 5 | TBMM 5 | Metin katmanında hafif OCR hataları |
| `subtopic_hatali` | 3 | HİGM 1, Mevzuat 1, TBMM 1 | Alt konu yanlış atanmış |
| `metin_sonu_artifact` | 2 | Mevzuat 2 | Belge sonunda biçim kalıntısı (metadata hatasıyla birlikte işaretli) |
| `kapak_yazisi` | 1 | TBMM 1 | Kapak yazısı temizlenmemiş |
| `ocr_bosluk` | 1 | TBMM 1 | Kelime içi boşluk bozukluğu |
| `tarih_uyumsuz` | 1 | Yargıtay 1 | Metadata tarihi ile metindeki tarih uyuşmuyor |
| `yil_uyumsuz` | 1 | Yargıtay 1 | Metadata yılı ile metindeki yıl uyuşmuyor |
| `anonim_maske` | 1 | Yargıtay 1 | Anonimleştirme maskesi metni bozmuş |
| `maske_tarih_madde` | 4 | Yargıtay 4 | Maskeleme tarih ya da madde numarasının bir kısmını da örtmüş (not olarak işaretlendi; 4 dokümandan 3'ü kontrollerin hepsinden geçti, 1'i alan dışı) |

Bir doküman birden fazla hata türü alabilir.

**Alt konu etiketi** ayrıca 60 dokümanda ölçüldü (her alt konudan en az 5): **48/60 doğru (%80)**. En sık karışıklık, hakem heyeti ve dava sürecini anlatan kararların `ayipli_mal_hizmet` olarak etiketlenmesidir (3 örnek).

### 1.4 Değerlendirme

- **Okunabilirlik %100:** pdfplumber çıktısında okunamayan belge yok. Final corpus'ta 5'ten fazla bozuk kodlama harfi (ð, ý, þ…) içeren kayıt da yok. TBMM belgelerindeki hafif OCR hataları okunabilirliği bozmuyor.
- **Alan dışı %6,7:** `ceza_dairesi` ve `kanun_atfi_yok` filtreleri 63 kararı eledi, ama 6502'ye atıf yaptığı hâlde tüketici uyuşmazlığı olmayan kararlar (ör. tacirler arası haksız rekabet) kaldı. AYM'de oran yüksek (3/10): norm denetimi kararlarının bir kısmı 6502 ile birlikte başka kanun hükümlerini de inceliyor.
- **Header / footer %6,7:** Hataların 8'i tek bir nedenden geliyor: HİGM belgelerindeki boş şablon alanları. Tekrar eden satır kuralı bunları yakalamıyor, çünkü her belgede yalnızca bir kez geçiyorlar.
- **Metadata %82:** 27 hatanın 25'i Yargıtay dışı belgelerde yayın yılının olmamasından kaynaklanıyor; bu eksiklik 47 belgeyle sınırlı. Mevzuat ve HİGM'de eksik yıl hata sayılmazsa oran %93,3'tür (140 / 150); kalan 10 hata 6 TBMM belgesi (url de eksik), alt konusu yanlış 1 HİGM ve 1 mevzuat belgesi ve tarihi / yılı uyuşmayan 2 Yargıtay kararıdır.

## 2. Instruction Dataset

### 2.1 Örnekleme

`scripts/30_instruction_kalite_ornek.py` ile 180 örnek seçildi (seed 42). Küçük kategorilerin ölçülebilmesi için sabit kotalar kondu (kapsam_disi 20, senaryo_analiz 15, karar_ozet 15, sure_sayi_kosul 35, diğerleri en az 10), kalanı tüm havuzdan rastgele tamamlandı. Her örneğin yanına kaynak dokümandan, cevaptaki sayıların geçtiği kesit eklendi; böylece cevap kaynakla karşılaştırılabildi. Örnekler bağlam eklenmiş derlemeden alındı, yani modele verilecek talimat-cevap çiftinin kendisi incelendi. **180 örneğin hepsi elle incelendi.**

| Görev türü | Örnek |
|---|---|
| sure_sayi_kosul | 43 |
| durum_hak_cozum | 26 |
| kapsam_disi | 23 |
| tanim_aciklama | 22 |
| karar_ozet | 18 |
| senaryo_analiz | 18 |
| surec_adim | 17 |
| karsilastirma | 13 |
| **Toplam** | **180** |

### 2.2 Kontroller ve sonuçlar

| Kontrol | Soru | Başarılı | Oran |
|---|---|---|---|
| Talimat anlaşılır | Talimat tek başına anlaşılıyor mu? | 173 / 180 | %96,1 |
| Cevap karşılıyor | Cevap talimatın istediğini yapıyor mu? | 163 / 180 | %90,6 |
| Kaynakla tutarlı | Cevaptaki bilgi kaynak dokümanda var mı, kaynakla çelişiyor mu? | 126 / 157 | %80,3 |
| Tür doğru | Örnek etiketlendiği görev türüne uyuyor mu? | 171 / 180 | %95,0 |
| Dil / üslup uygun | Türkçe doğru mu, hedef kullanıcıya uygun mu? | 169 / 180 | %93,9 |
| **Beş kontrolün hepsinden geçen** | | **133 / 180** | **%73,9** |

`kapsam_disi` örneklerinin 23'ünde kaynak doküman içeriksel değildir (soru bilerek alan dışından üretilir), bu yüzden "kaynakla tutarlı" kontrolü bu örneklerde uygulanmadı ve oran 157 örnek üzerinden hesaplandı.

**Görev türü bazında:**

| Görev türü | n | Talimat | Cevap | Kaynak | Tür | Dil | Hepsinden geçen |
|---|---|---|---|---|---|---|---|
| kapsam_disi | 23 | 23 | 23 | - | 23 | 23 | 23 (%100) |
| sure_sayi_kosul | 43 | 42 | 43 | 43 | 43 | 42 | 42 (%97,7) |
| karar_ozet | 18 | 18 | 17 | 18 | 17 | 17 | 15 (%83,3) |
| karsilastirma | 13 | 13 | 13 | 11 | 13 | 12 | 10 (%76,9) |
| senaryo_analiz | 18 | 14 | 14 | 14 | 18 | 17 | 11 (%61,1) |
| durum_hak_cozum | 26 | 24 | 21 | 20 | 26 | 19 | 15 (%57,7) |
| surec_adim | 17 | 17 | 16 | 10 | 17 | 17 | 9 (%52,9) |
| tanim_aciklama | 22 | 22 | 16 | 10 | 14 | 22 | 8 (%36,4) |

### 2.3 Hata türleri

| Hata türü | Örnek | Açıklama |
|---|---|---|
| `kaynakla_celisiyor` | 31 | Cevapta kaynakta olmayan (uydurma) ya da kaynakla çelişen bilgi |
| `talimati_karsilamiyor` | 17 | Cevap eksik ya da soruya yanıt vermiyor |
| `bozuk_dil` | 11 | Bozuk Türkçe ya da hedef kullanıcıya uymayan ağır hukuk dili |
| `yanlis_tur` | 9 | Görev türü etiketi yanlış (8'i tanım sorusu olmayan tanim_aciklama örneği, 1'i mevzuattan üretilmiş karar özeti) |
| `belirsiz_talimat` | 7 | Talimat tek başına anlaşılmıyor |

Bir örnek birden fazla hata türü alabilir. En az bir hatası olan örnek sayısı 47'dir.

### 2.4 Değerlendirme

- **En güçlü kategoriler** `kapsam_disi` (%100) ve `sure_sayi_kosul` (%97,7). Alan dışı reddetme cevapları tutarlı; kısa, tek bilgili sorularda LLM kaynağa sadık kalıyor.
- **En zayıf kategori `tanim_aciklama` (%36,4).** 22 tanımın 12'si kaynakla tutarsız, 8'i tanım sorusu değil. Model kavramı kaynak metinden değil genel bilgisinden tanımlıyor ve yer yer yanlış ayrıntı ekliyor (ör. ayıplı araçta değişim için eski yönetmelikteki arıza sayıları); bazı cevaplar da kullanıcının görmediği metne "Metindeki olayda…" diye gönderme yapıyor.
- **surec_adim (%52,9):** Tür ve dil sorunsuz, ama 17 cevabın 7'si kaynakla tutarsız. Eski kararlardaki hakem heyeti parasal sınırları güncelmiş gibi veriliyor ya da genel süreç yerine o davanın kendi seyri anlatılıyor.
- **durum_hak_cozum (%57,7) ve senaryo_analiz (%61,1):** Bu görevler modelden kaynakta olmayan bir tüketici olayı kurgulamasını istiyor; model olayı yazarken kaynakta olmayan hukuki sonuçlar da ekliyor. Uzun cevaplarda dil ağırlaşıyor (durum_hak_cozum'da 7 dil hatası).
- İncelenen örneklerde kaynakla tutarsızlık oranı %19,7'dir (31 / 157).

### 2.5 Otomatik ölçünün elle kontrolle karşılaştırılması

`28_build_instruction_dataset.py` cevabın kaynak kesitte desteklenip desteklenmediğini otomatik ölçer (cevaptaki sayılar kesitte geçiyor mu, cevap kelimelerinin kökleri kesitte ne oranda bulunuyor). Bu ölçü, elle bakılan 157 örnekte "kaynakla tutarlı" işaretiyle karşılaştırıldı (`reports/instruction_destek_dogrulama.csv`):

| Elle \ Otomatik | Geçer | Elenir |
|---|---|---|
| Kaynakla tutarlı (E) | 124 | 2 |
| Kaynakla tutarsız (H) | 25 | 6 |

Ölçü doğru örnekleri neredeyse hiç elemiyor (126'dan 2'si), ama tutarsız örneklerin yalnızca 6 / 31'ini yakalıyor. Kelime ve sayı örtüşmesi, kaynakta olmayan bir hukuki sonucu ya da yanlış bir ayrıntıyı ancak kısmen tespit edebiliyor. Bu yüzden otomatik ölçü bir ön eleme olarak kullanıldı; içerik doğruluğunun asıl ölçüsü elle kontroldür.

Bu karşılaştırma bir ayarı da değiştirdi: ilk sürümde `durum_hak_cozum` için de %50 eşiği kullanılıyordu ve elle doğru işaretlenen 20 örneğin 8'ini eliyordu. Olay kurgulayan görevlerde cevabın kelimeleri doğası gereği kaynakta daha az geçtiği için bu görevlerin eşiği %25'e indirildi; kanun numarası olarak geçen 6502 ve 4077 de sayı kontrolünden çıkarıldı.

### 2.6 Yapılan işlem

- En az bir kontrolden kalan **47 örnek setten çıkarıldı.** Bu işlem `scripts/28_build_instruction_dataset.py --elle-kontrol reports/instruction_kalite_ornek.csv` ile yapılır; elenen örnekler `data/instruction/removed/removed_auto.jsonl` dosyasına `elle_kontrol_hatali` nedeniyle yazılır.
- Beş kontrolün hepsinden geçen **133 örnek** final sette durur ve `verified = true`, `verified_by = "Mustafa Enes Koçaslan"` olarak işaretlidir. Elle doğrulanmış örnekler otomatik elemelerden muaftır.
- Tanım kategorisindeki bulgu üzerine iki kural eklendi: (1) cevabı kullanıcının görmediği metne dayanan örneklere kaynak metin eklenir, cevap metinde desteklenmiyorsa elenir; (2) bağlam eklenmeyen tanım cevapları da kaynak kesite karşı doğrulanır (`--kaynak-dogrula tanim_aciklama`). Bu iki kuralla tanım örneklerinden 91'i elendi (bağlam eklemede 50, kaynak doğrulamada 41).
- Kalan örnekler `verified = false` olarak kalır: otomatik kontrollerden geçmiştir ama elle doğrulanmamıştır.

## 3. Otomatik kontroller

### 3.1 Corpus

| Kontrol | Sonuç |
|---|---|
| Boş metinli kayıt | 0 |
| En kısa doküman | 1.480 karakter (alt sınır 200) |
| Tekrarlı `document_id` | 0 |
| 5+ bozuk kodlama harfi içeren kayıt | 0 |
| Birden fazla kümeye düşen doküman (sızıntı) | 0 |
| Türkçe dışı kayıt (langdetect) | 0 |
| `title` / `url` doluluğu | title %100, url %99,8 (yalnızca 6 TBMM belgesinde yok) |
| Ham dosya bütünlüğü (SHA-256) | 59 PDF OK |
| Kişisel veri taraması (e-posta, telefon, TCKN, IBAN) | TCKN ve IBAN: 0. Bulunan 1 telefon ve 1 banka hesap numarası maskelendi (`27_mask_pii.py`). Kalan 5 "telefon" eşleşmesi ürün stok numarası, 4 "e-posta" eşleşmesi internet sitesi adı ve kurumsal KEP adresi |
| İsim kontrolü (30 Yargıtay kararı, elle) | Gerçek kişi adı bulunmadı |
| Yakın kopya eşiği (30 çift, elle) | 30/30 çift kopya (aynı karar ya da aynı gerekçeli seri dava kararı); eşiğe en yakın 5 sınır çifti (Jaccard 0,831–0,834) dahil |

### 3.2 Instruction

| Kontrol | Sonuç |
|---|---|
| Boş talimat / cevap | 0 |
| Tekrarlı `id` | 0 |
| Kaynak dokümanı eksik ya da corpus'ta olmayan | 0 |
| Aynı talimat + aynı kaynak (tekrar) | 2 (elendi) |
| Kullanıcının görmediği metne dayanan örnek | 1.461 örneğe kaynak kesiti eklendi; cevabı kesitte desteklenmeyen 108 örnek elendi (kelime kapsaması düşük 95, sayı kesitte yok 13) |
| Bağlamsız tanım cevaplarının kaynak doğrulaması | 300 örnekten 41'i elendi |
| Birden fazla kümeye düşen kaynak doküman | 0 |
| Corpus bölmesiyle uyuşmayan örnek | 0 |
| Kişisel veri (ham 3.476 örnek) | 0 |
| Atıf doğrulama (`25_verify_citations.py`, `26_remove_suspicious.py`) | 26 çalıştırıldığında setteki 2.709 örnekten 35'i (%1,3) atfı doğrulanamadığı için çıkarıldı (`reports/instruction_elenen.csv`). Final sette şüpheli 0; doğrulanan 26 örnek |

**Atıf doğrulamanın sınırı.** `25_verify_citations.py` cevaptaki tırnaklı alıntıları, esas / karar numaralarını ve madde numaralarını kaynak metinde arar. Cevapların büyük çoğunluğu alıntı ya da numara içermediği için bu kontrol örneklerin yalnızca %0,8'inde uygulanabildi.

## 4. Sonuç

- **Corpus:** Okunabilirlik tam. Corpus'un %97,9'unu oluşturan Yargıtay kararlarında dört kontrolün hepsinden geçme oranı %93,0. Genel oranı düşüren eksik yayın yılıdır; bu eksiklik 47 Yargıtay dışı belgeyle sınırlı.
- **Instruction:** Alan dışı reddetme, kısa bilgi soruları ve karar özetleri güçlü (%83–100). Zayıf nokta, LLM'in kaynakta olmayan bilgi eklemesi: tanım (%36,4), süreç (%52,9) ve olay kurgulayan görevlerde (%58–61). İncelenen 47 hatalı örneğin hepsi çıkarıldı; bulgular üzerine tanım ve metne dayanan cevaplar için iki otomatik kural eklendi ve 91 tanım örneği daha elendi. Otomatik kaynak ölçüsü tutarsız örneklerin ancak bir kısmını yakaladığı için, eğitim sonuçları yorumlanırken bu dört kategorideki kalan hata payı göz önünde tutulmalı; final döneminde bu kategorilerden ikinci bir elle kontrol örneklemi alınması planlanıyor.
