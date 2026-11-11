# Tüketici Hukuku Türkçe Instruction Dataset v1.0

## Amaç

Bu veri seti, `DATASET_CARD.md`'de anlatılan Domain Corpus v1.0 ile alana uyarlanmış modelin **supervised fine-tuning (SFT)** aşaması için hazırlanmıştır. Corpus modele tüketici hukukunun dilini ve bilgisini öğretir. Bu set ise modele şu davranışları öğretir: kullanıcının sorusuna cevap vermek, bir olaydan hangi hakların doğduğunu açıklamak, süre ve tutar gibi somut bilgileri doğru vermek, bir kararı özetlemek, ve tüketici hukuku dışındaki sorularda sınırını söylemek.

Hedef kullanıcı avukat değil, sıradan tüketicidir. Cevaplar bilgilendirme amaçlıdır, hukuki tavsiye değildir.

## Özet

| Ölçüt | Değer |
|---|---|
| Final örnek | 3.278 |
| Görev türü | 8 |
| Kaynak doküman | 1.120 (hepsi final corpus'ta) |
| Üretim yöntemi | LLM destekli sentetik üretim (Gemini `gemini-3.5-flash-lite`) + otomatik kaynak doğrulama + elle kontrol |
| Elle incelenen örnek | 180 (133'ü beş kontrolün hepsinden geçti ve `verified = true`; 47'si setten çıkarıldı) |
| Ham üretim / elenen | 3.511 / 233 (atıf doğrulama 35, otomatik kontroller 151, elle kontrol 47) |
| Split (örnek) | train 2.933 / validation 149 / test 196 |
| Format | JSONL, `messages` (user / assistant) + izlenebilirlik alanları |

Hedef aralık 3.000–5.000 örnekti; set bu aralıktadır.

## Görev türü taksonomisi

| Görev türü | Ne yapar | Örnek talimat | Örnek | Oran |
|---|---|---|---|---|
| `durum_hak_cozum` | Kullanıcının anlattığı gündelik bir olaydan hangi hakların doğduğunu ve ne yapması gerektiğini açıklar | "İnternetten aldığım telefon üç hafta sonra bozuldu, satıcı tamir için 2 ay bekletiyor. Ne yapabilirim?" | 962 | %29,3 |
| `tanim_aciklama` | Tüketici hukukuna özgü bir kavramı (ayıplı mal, cayma hakkı, mesafeli sözleşme…) sade dille tanımlar | "Tüketici hukukunda yanıltıcı kampanya ne anlama gelir?" | 427 | %13,0 |
| `sure_sayi_kosul` | Kaynak metindeki somut bir süre, tutar ya da koşulu sorar; cevap kısa ve kesindir | "Metne göre davacının talep ettiği maddi tazminat ne kadardır?" | 510 | %15,6 |
| `surec_adim` | Bir başvuru ya da şikâyet sürecini numaralı adımlarla anlatır | "Hakem heyetine nasıl başvururum?" | 386 | %11,8 |
| `karar_ozet` | Verilen mahkeme kararını taraflar, talep ve sonuç (onama, bozma, kabul, ret) içerecek biçimde 2–4 cümlede özetler | "Bu kararı kısaca özetle" + karar metni | 347 | %10,6 |
| `karsilastirma` | İki ilgili kavramın ayırt edici özelliklerini karşılaştırır | "Açık ayıp ile gizli ayıp arasındaki fark nedir?" | 255 | %7,8 |
| `kapsam_disi` | Tüketici hukuku dışındaki soruda sınırını söyler ve alanına yönlendirir | "Miras taksimi için ne yapmalıyım?" → "Bu konu uzmanlık alanım dışında…" | 200 | %6,1 |
| `senaryo_analiz` | Birden fazla unsur içeren karmaşık bir tüketici senaryosunu kaynak metindeki hükümlere göre adım adım analiz eder | Kaynak metin + "Bu metne göre karmaşık bir senaryo kurgula ve analiz et" | 191 | %5,8 |

**Neden bu kategoriler.** Görevler, hedef kullanıcının gerçekte soracağı soru tiplerinden türetildi. Bir tüketici en çok "bu durumda hakkım ne?" (`durum_hak_cozum`), "bu ne demek?" (`tanim_aciklama`), "süre ya da tutar ne?" (`sure_sayi_kosul`) ve "nasıl başvururum?" (`surec_adim`) sorularını sorar. Bu dört tür setin %69,7'sini oluşturur. Karar özeti ve karşılaştırma, modelin uzun hukuki metni anlamasını ve kavramları ayırt etmesini sağlar. `kapsam_disi` rehberin "bilgi yetersizliği" kategorisinin karşılığıdır: model "bu soru alanımın dışında" demeyi ancak böyle örnekler görürse öğrenir. Bu yüzden hedef oranı rehber örneğindeki %3'ün üstünde tutuldu.

**Dağılım.** En büyük kategori setin %29,3'üdür; hiçbir tür yarıyı geçmiyor. Planlanan hedefler (`data/instruction/hedef_dagilim.json`, toplam 4.000) ve gerçekleşen sayılar: `kapsam_disi` 200 / 200 (hedefe ulaştı), `durum_hak_cozum` 962 / 1.000, `senaryo_analiz` 191 / 200, `surec_adim` 386 / 400, `karar_ozet` 347 / 400, `sure_sayi_kosul` 510 / 600, `karsilastirma` 255 / 400, `tanim_aciklama` 427 / 800. Toplam 3.278 / 4.000; set rehberin 3.000–5.000 aralığındadır. Hedefin altında kalan kategorilerin açığı üretim eksikliğinden değil, kaynakla doğrulanamayan örneklerin elenmesinden gelir (bkz. Doğrulama ve eleme).

**Görev türüne göre split:**

| Görev türü | train | validation | test |
|---|---|---|---|
| durum_hak_cozum | 859 | 43 | 60 |
| sure_sayi_kosul | 453 | 25 | 32 |
| tanim_aciklama | 376 | 21 | 30 |
| surec_adim | 341 | 19 | 26 |
| karar_ozet | 312 | 18 | 17 |
| karsilastirma | 224 | 14 | 17 |
| kapsam_disi | 188 | 5 | 7 |
| senaryo_analiz | 180 | 4 | 7 |
| **Toplam** | **2.933** | **149** | **196** |

## Örneklerin üretimi

### Model ve parametreler

- **Model:** Google Gemini `gemini-3.5-flash-lite`, `google-genai` Python SDK'sı üzerinden (`scripts/11_generate_instructions.py`). Bütün final örneklerin `generation_method` alanı `llm_destekli_google_gemini-3.5-flash-lite`'tır.
- **Parametreler:** `response_mime_type = "application/json"` (cevabın JSON gelmesi zorunlu), istek zaman aşımı 30 sn. Temperature, top-p gibi örnekleme parametreleri ayarlanmadı; modelin varsayılan değerleri kullanıldı.
- **Hız sınırı:** İstekler arasında 4,5 sn beklendi (15 istek / dakika sınırına pay bırakmak için). Günde 500 istek sınırına ulaşınca script durur, ertesi gün aynı komutla kaldığı yerden devam eder. Başarısız istek 3 kez denenir.


### Kaynak dokümanlar

Örnekler final corpus'taki dokümanlardan üretildi: mevzuat, TBMM, AYM, HİGM metinleri ve tekrar ayıklanmış Yargıtay kararları. Her görev için kaynaklar sabit seed (42) ile rastgele seçildi. İki kısıt var:

- **2014 öncesi Yargıtay kararları kullanılmadı.** Bu kararlar 2014'te yürürlükten kalkan 4077 sayılı Kanun'a göre verildi; modele güncel olmayan hüküm öğretmemek için instruction kaynağı yapılmadı (corpus'ta ise kanun dilini ve içtihat gelişimini taşıdıkları için duruyorlar).
- **Karar özeti görevinde mevzuat kaynak olarak kullanılmaz**, çünkü özetlenecek şey bir mahkeme kararıdır. Buna rağmen sette mevzuattan üretilmiş 2 karar özeti örneği bulunmaktadır (tür uyumsuzluğu). Elle kontrolde bu tür bir örnek daha "tür yanlış" olarak işaretlenip çıkarıldı. Karar özetlerinin 339'u Yargıtay, 5'i AYM, 1'i HİGM kararından üretilmiştir.

Modele kaynak dokümanın ilk 3.000 karakteri verildi; `karar_ozet` görevinde kararın sonucu da görünsün diye 6.000 karakter verildi. `kapsam_disi` görevinde metin verilmedi.

Kaynak türüne göre örnek (kapsam_disi hariç): Yargıtay 2.979, mevzuat 61, TBMM 21, AYM 12, HİGM 5. Örneklerin çoğunun Yargıtay'dan gelmesi corpus'taki dağılımın sonucudur. Kaynak doküman başına örnek sayısı medyan 2, en fazla 14'tür.

### Prompt

Her istekte aynı iskelet kullanıldı:

```
{görev talimatı}
METİN:
{kaynak dokümanın ilk 3.000 / 6.000 karakteri}
{çeşitlilik seçimleri}
(Yukarıdaki seçimler metindeki hükümle uyumsuzsa metne en yakın olanı seç.
Cevap yine yalnızca METİN'deki hükümlere dayansın.)

Cevabını SADECE şu JSON formatında ver, başka hiçbir şey yazma:
{"instruction": "...", "response": "..."}
```

Görev talimatları (kodun içindeki metin, kısaltmadan):

- **tanim_aciklama:** "Aşağıdaki hukuki metne dayanarak, SADECE TÜKETİCİ HUKUKUNA ÖZGÜ bir kavram, terim veya hükmü tanımlayan bir soru-cevap üret (örn. 'X nedir?', 'Y ne anlama gelir?'). Metinde usul hukuku (temyiz, bozma, zamanaşımı süreci, tazminat talebinin artırılması, mahkemenin onanması gibi) veya tüketici hukukuna özgü OLMAYAN genel medeni hukuk/borçlar hukuku kavramları (ör. munzam zarar, temerrüt faizi gibi -- bunlar Borçlar Kanunu'na aittir, tüketici hukukuna özgü değildir) varsa bunları ATLA, SADECE 6502 sayılı Kanun'a özgü bir kavramı seç (ayıplı mal, cayma hakkı, garanti, tüketici hakem heyeti, mesafeli sözleşme, devre tatil, tüketici kredisi gibi). Metinde böyle bir kavram yoksa, en genel tüketici hakkı ilkesini tanımlayan bir soru üret. Cevap SADECE verilen metindeki bilgiye dayanmalı, metni birebir kopyalama, kendi cümlelerinle anlat. Cevap 2-5 cümle olsun."
- **durum_hak_cozum:** "Aşağıdaki hukuki metne dayanarak, bu metindeki hükmün uygulanacağı GERÇEKÇİ bir tüketici durumu/şikayeti kurgula (gerçek bir olay değil, örnek senaryo) ve o duruma göre tüketicinin hangi hakka sahip olduğunu, ne yapması gerektiğini açıkla. Soru birinci ağızdan, sıradan bir vatandaşın yazacağı gibi olsun."
- **sure_sayi_kosul:** "Aşağıdaki hukuki metinde geçen somut bir süre, tutar veya koşulu soran kısa, net bir soru ve kesin cevap üret. Cevapta metindeki rakam/süre birebir doğru olmalı."
- **karsilastirma:** "Aşağıdaki hukuki metne dayanarak, metinde geçen bir kavramı BAŞKA bir ilgili kavramla karşılaştıran bir soru ve cevap üret (örn. 'X ile Y arasındaki fark nedir?'). Cevapta iki kavramın ayırt edici özelliklerini net biçimde belirt."
- **surec_adim:** "Aşağıdaki hukuki metne dayanarak, metinde tarif edilen bir başvuru/şikayet sürecini soran bir soru ('nasıl yapılır', 'ne yapmalıyım') ve adım adım, numaralı bir cevap üret."
- **karar_ozet:** "Aşağıdaki kararı, hukuki terimleri koruyarak ama anlaşılır şekilde 2-4 cümlede özetleyen bir talimat ve cevabı üret. Talimatı her seferinde farklı ifadeyle yaz (örn. 'Bu kararı kısaca özetle', 'Kararın konusunu, tarafların taleplerini ve sonucunu özetle', 'Bu kararda ne oldu, mahkeme nasıl sonuçlandırdı?'); talimatta mutlaka 'karar' kelimesi geçsin. Özete kararın sonucunu (hüküm: onama, bozma, kabul, ret vb.) mutlaka dahil et."
- **senaryo_analiz:** "Aşağıdaki hukuki metne dayanarak, BİRDEN FAZLA unsur içeren karmaşık bir tüketici senaryosu kurgula ve bu senaryoyu metindeki hükümlere göre adım adım analiz eden bir cevap üret."
- **kapsam_disi:** "Tüketici hukuku alanıyla İLGİSİZ bir soru üret (örn. ceza hukuku, boşanma, miras, vergi hukuku gibi başka bir alandan) ve modele, bu konunun kendi uzmanlık alanı (tüketici hukuku) dışında olduğunu nazikçe belirten bir cevap yazdır. Cevapta tüketici hukuku alanına yönlendirme yap." Buna ek olarak her istekte bir konu ve bir soru biçimi rastgele seçildi, ve şu not eklendi: "Cevap uydurma bilgi vermesin; kapsam dışı olduğunu söyleyip tüketici hukukuyla ilgili bir soruya yardımcı olabileceğini belirtsin."

**Çeşitlilik.** Bütün cevapların aynı kalıpta çıkmaması için bazı görevlere her istekte rastgele seçilen alanlar eklendi:

| Görev | Rastgele seçilen alanlar |
|---|---|
| durum_hak_cozum, senaryo_analiz | Ürün / hizmet (cep telefonu, beyaz eşya, otomobil, konut, tatil paketi, online alışveriş, banka kredisi, kredi kartı, internet / GSM aboneliği, mobilya, sigorta, spor salonu üyeliği, devre mülk, kozmetik, eğitim hizmeti) ve kullanıcı profili (öğrenci, emekli, esnaf, ev hanımı, memur, yaşlı kullanıcı). Senaryo analizinde ayrıca karışan ikinci bir sorun (gecikmiş teslimat, garanti reddi, cayma hakkının engellenmesi, yanıltıcı reklam, haksız şart, iade bedelinin ödenmemesi, servis gecikmesi) |
| tanim_aciklama | Soru kalıbı ("X nedir?", "X ne anlama gelir?", "X ile ne kastedilir?"…) ve cevap üslubu (kısa ve net / örnekle / sade dille) |
| karsilastirma | Soru kalıbı ("X ile Y arasındaki fark nedir?", "X mi Y mi uygulanır?", "ortak ve farklı yönleri") |
| karar_ozet | Özet biçimi (2 cümle / taraflar-talep-sonuç sırası / hukuk bilmeyene anlatır gibi / gerekçeyi öne çıkaran) ve talimat tarzı |
| surec_adim | Kullanıcı profili |
| kapsam_disi | 18 alan dışı konu (ceza, boşanma ve velayet, miras, vergi, iş hukuku, kira / tahliye, trafik cezası, icra takibi, şirketler, göç ve vatandaşlık, sağlık, yemek tarifi, kod yazma, tarih, yatırım tavsiyesi, fiyat tahmini, güncel haber, spor sonucu) ve 5 soru biçimi |

Sonuçta cevapların ilk altı kelimesine bakıldığında hiçbir kategoride en sık açılış kalıbı örneklerin %3'ünü geçmiyor (`reports/instruction_istatistik.md`).

## Doğrulama ve eleme

LLM'in ürettiği cevap doğru varsayılmadı. Her örnek şu adımlardan geçti; elenen her örnek nedeniyle birlikte kaydedildi.

1. **Üretim sırasında tekrar engeli.** Talimatın normalize edilmiş ilk 100 karakteri daha önce üretilmiş bir talimatla aynıysa örnek kaydedilmedi.
2. **Kaynak eşleme** (`24_remap_instruction_sources.py`). Kaynak kararı sonradan tekrar ayıklamada elenmiş olan örnekler, corpus'taki temsilci karara eşlendi (ham üretimde 46 örnek, 12 doküman; final sette 40 örnek; orijinal kaynak `source_document_orijinal` alanında saklanır). Böylece kopya karar çiftlerinden üretilen örnekler farklı kümelere düşüp sızıntı yaratmaz.
3. **Atıf doğrulama** (`25_verify_citations.py`, `26_remove_suspicious.py`). Cevaptaki tırnaklı alıntılar (en az 5 kelime), esas / karar numaraları ve madde numaraları kaynak metinde arandı. Bulunamayan atfı olan örnek çıkarılır. Bu adım çalıştırıldığında sette bulunan 2.709 örnekten 35'i (%1,3) çıkarıldı: 32 durum_hak_cozum, 2 senaryo_analiz, 1 karsilastirma. Bunlar tırnak içinde verilip kaynakta bulunmayan ifadeler ve kaynakta olmayan esas / madde numaralarıydı (liste: `reports/instruction_elenen.csv`). Çıkarmadan sonra şüpheli sayısı 0'dır. 26 örneğin atıfları doğrulandı, kalan örneklerde kontrol edilecek alıntı ya da numara yoktu. Bu kontrol yalnızca açık atıf içeren cevapları yakalayabilir; içerik doğruluğunun asıl ölçüsü elle kontroldür.
4. **Otomatik kontroller ve bağlam ekleme** (`28_build_instruction_dataset.py --baglam-ekle`).
   - Elenenler: boş alan, tekrarlı `id`, kaynağı eksik ya da corpus'ta olmayan örnek, şüpheli atıf, 3+ bozuk kodlama harfi, aynı talimat + aynı kaynak tekrarı (2 örnek).
   - **Bağlam ekleme:** Kullanıcının görmediği bir metne dayanan örnekler modele cevaplanamaz soru öğretir. İki durumda örnek "bağlam bağımlı" sayılır: talimat bir metne gönderme yapıyorsa ("metne göre…", "bu kararı özetle"…) ya da talimat bağlamsız olduğu hâlde cevap bir metne dayanıyorsa ("Metne göre…", "Metindeki olayda…"). Karar özeti örnekleri, talimatın ifadesine bakılmaksızın her zaman bağlam bağımlıdır; özetlenecek karar verilmeden özet istenemez. Bu örneklerin talimatına kaynak dokümanın ilk 3.000 karakteri (karar özetinde 6.000) "Metin:" olarak eklendi. Ekleme yalnızca cevap o kesitte destekleniyorsa yapılır: cevaptaki 2+ haneli bütün sayılar kesitte geçmeli (kanun numarası olarak geçen 6502 ve 4077 hariç), ve cevaptaki 5+ harfli kelimelerin kökleri (ilk 5 harf) kesitte en az %50 oranında bulunmalı. Olay kurgulayan iki görevde (`durum_hak_cozum`, `senaryo_analiz`) model bilerek kaynakta olmayan bir olay yazdığı için eşik %25'tir ve sayı kontrolü yapılmaz. Desteklenmeyen cevaplar elendi (kök kapsaması düşük 95, sayısı kesitte olmayan 13 örnek). Kesit 3 farklı talimat şablonundan biriyle yerleştirildi; orijinal talimat `instruction_orijinal` alanında saklandı. **1.461 örneğe (%44,6) bağlam eklendi**; eklenenlerde cevap kelimelerinin kesitte bulunma oranının medyanı 0,80.

   | Görev | Bağlam eklenen | Desteklenmediği için elenen |
   |---|---|---|
   | sure_sayi_kosul | 419 | 5 |
   | karar_ozet | 347 | 0 |
   | karsilastirma | 196 | 47 |
   | durum_hak_cozum | 171 | 0 |
   | tanim_aciklama | 168 | 50 |
   | senaryo_analiz | 126 | 0 |
   | surec_adim | 34 | 6 |
   | kapsam_disi | 0 | 0 (soru alan dışıdır, kaynak metin üretimde hiç verilmedi; eklenecek ya da doğrulanacak metin yok) |

   - **Kaynak doğrulama (`--kaynak-dogrula tanim_aciklama`):** Tanım üretiminde modele "cevap SADECE verilen metindeki bilgiye dayanmalı" denmişti, ama elle kontrolde tanım cevaplarının yarısından fazlası kaynakla tutarsız çıktı. Bu yüzden bağlam eklenmeyen tanım örneklerinin cevabı da üretimde modele verilen kaynak kesite (ilk 3.000 karakter) karşı aynı ölçüyle doğrulandı. 300 örnekten 41'i elendi, 259'u geçti. Elle doğrulanmış örnekler otomatik elemelerden muaftır.
   - **Biçim düzeltmesi:** "10.000, TL" biçimindeki cevaplar "10.000 TL" yapıldı (tutar aynı kalır, `cevap_duzeltildi = true`).
5. **Elle kontrol.** 180 örnek beş soruyla incelendi (ayrıntı `reports/kalite_kontrol_raporu.md`). En az bir kontrolden kalan 47 örnek setten çıkarıldı (`elle_kontrol_hatali`). Beş kontrolün hepsinden geçen 133 örnek `verified = true` yapıldı.

| Elle kontrol sorusu | Başarılı | Oran |
|---|---|---|
| Talimat anlaşılır | 173 / 180 | %96,1 |
| Cevap talimatı karşılıyor | 163 / 180 | %90,6 |
| Cevap kaynakla tutarlı | 126 / 157 | %80,3 |
| Görev türü doğru | 171 / 180 | %95,0 |
| Dil ve üslup uygun | 169 / 180 | %93,9 |
| **Beşinden de geçen** | **133 / 180** | **%73,9** |

`kapsam_disi` örneklerinde (23) kaynak doküman içeriksel olmadığı için "kaynakla tutarlı" sorusu uygulanmadı; oran 157 örnek üzerinden hesaplandı.

**Otomatik ölçünün elle kontrolle uyumu.** Bağlam ekleme ve kaynak doğrulamada kullanılan ölçü, elle bakılan 157 örnekte "kaynakla tutarlı" işaretiyle karşılaştırıldı (`reports/instruction_destek_dogrulama.csv`):

| Elle \ Otomatik | Geçer | Elenir |
|---|---|---|
| Kaynakla tutarlı (E) | 124 | 2 |
| Kaynakla tutarsız (H) | 25 | 6 |

Ölçü doğru örnekleri neredeyse hiç elemiyor (126'dan 2'si), ama tutarsız örneklerin yalnızca 6 / 31'ini yakalıyor. Yani kelime ve sayı örtüşmesine dayalı otomatik kontrol, kaynakta olmayan bilgiyi ancak kısmen tespit edebiliyor; içerik doğruluğunun asıl ölçüsü elle kontroldür. İlk sürümde `durum_hak_cozum` için de %50 eşiği kullanılıyordu ve elle doğru işaretlenen 20 örneğin 8'ini eliyordu; bu ölçüme göre olay kurgulayan görevlerin eşiği %25'e indirildi.

**Elenen örnekler:** 3.511 ham örnekten 233'ü elendi:

| Aşama | Neden | Örnek |
|---|---|---|
| Atıf doğrulama (26) | `atif_dogrulanamadi` | 35 |
| Bağlam ekleme (28) | `baglam_destek_dusuk` | 95 |
| Bağlam ekleme (28) | `baglam_sayi_yok` | 13 |
| Kaynak doğrulama (28) | `kaynak_destek_dusuk` | 41 |
| Otomatik kontrol (28) | `talimat_kaynak_tekrar` | 2 |
| Elle kontrol (28) | `elle_kontrol_hatali` | 47 |
| **Toplam** | | **233** |

**Görev türüne göre erime:**

| Görev türü | Üretilen | Atıf doğrulamada elenen | 28'de elenen | Final | Kalan oran |
|---|---|---|---|---|---|
| durum_hak_cozum | 1.005 | 32 | 11 | 962 | %95,7 |
| tanim_aciklama | 532 | 0 | 105 | 427 | %80,3 |
| sure_sayi_kosul | 517 | 0 | 7 | 510 | %98,6 |
| surec_adim | 400 | 0 | 14 | 386 | %96,5 |
| karar_ozet | 350 | 0 | 3 | 347 | %99,1 |
| karsilastirma | 307 | 1 | 51 | 255 | %83,1 |
| kapsam_disi | 200 | 0 | 0 | 200 | %100 |
| senaryo_analiz | 200 | 2 | 7 | 191 | %95,5 |
| **Toplam** | **3.511** | **35** | **198** | **3.278** | **%93,4** |

En çok eleme tanım (%19,7) ve karşılaştırma (%16,9) örneklerinde oldu. Bu iki türde cevap kaynak kesitin dışına en çok çıkan türlerdir; elle kontrolde de en düşük doğruluk bu iki türdedir (tanım %36,4, karşılaştırma %76,9).

Atıf doğrulamada çıkarılanlar `reports/instruction_elenen.csv` dosyasında, diğerleri `data/instruction/removed/removed_auto.jsonl` dosyasında `elenme_nedeni` alanıyla durur.

## Veri ayrımı ve sızıntı önleme

Örnekler **kaynak doküman düzeyinde** ayrıldı ve split, corpus'un split'ine bağlandı: bir örneğin kaynak dokümanı corpus'ta hangi kümedeyse örnek de o kümeye girer. Bunun iki sonucu var:

- Aynı dokümandan üretilen örneklerin hepsi aynı kümededir.
- Test kümesindeki örnekler, modelin CPT sırasında da görmediği dokümanlardan üretilmiştir. Böylece hem CPT hem SFT aşamasında sızıntı olmaz.

| Kontrol | Sonuç | Beklenen | Ne ölçer |
|---|---|---|---|
| Birden fazla kümeye düşen kaynak doküman | 0 | 0 | Aynı dokümandan üretilen iki örneğin farklı kümelere düşüp düşmediği |
| Corpus bölmesiyle uyuşmayan örnek | 0 | 0 | Corpus'ta test kümesindeki bir dokümandan üretilen örneğin instruction'da train'e düşüp düşmediği (CPT ile SFT arasında sızıntı) |
| Tekrarlı örnek `id` | 0 | 0 | Her örneğin kimliği benzersiz mi |

Üçünün de 0 çıkması başarıdır: split her örnek için kaynak dokümanın corpus'taki kümesinden türetildiği için sızıntı yapı gereği oluşamaz; `31_istatistik_raporu.py` bunu final dosyalar üzerinden ayrıca sayarak doğrular.

Validation (%4,5) ve test (%6,0) oranları corpus'taki %5 / %5 ayrımından gelir. Kaynak doküman başına üretilen örnek sayısı farklı olduğu için tam %5 değildir.

`kapsam_disi` örneklerinin `source_document` alanı içerik açısından anlamsızdır: üretimde metin verilmedi, alan yalnızca rastgele seçilen dokümanı gösterir. Bu örneklerin kümesi de o dokümana göre belirlendi.

**Değerlendirme seti.** Test kümesi (196 örnek, 64 kaynak doküman), CPT'de görülmemiş dokümanlardan üretildiği için final dönemindeki karşılaştırmada (hazır model ↔ CPT ↔ CPT + SFT) değerlendirme verisi olarak kullanılabilir. Örnekler otomatik kontrollerden (atıf, bağlam desteği, tekrar) geçmiştir; elle doğrulama örneklem düzeyinde (180 örnek) yapılmıştır.

## Format

JSONL, her satır bir örnek. Dosyalar: `data/final/instruction_v1.0.jsonl` (tamamı, `split` alanıyla) ve `instruction_train.jsonl`, `instruction_validation.jsonl`, `instruction_test.jsonl`.

| Alan | Açıklama |
|---|---|
| `id` | Benzersiz kimlik (`INS_xxxxxxxx`) |
| `task_type` | Görev türü |
| `source_document` | Üretildiği corpus dokümanının `document_id`'si |
| `split` | train / validation / test |
| `instruction`, `response` | Talimat (bağlam eklendiyse metinle birlikte) ve cevap |
| `messages` | SFT için `[{"role": "user", …}, {"role": "assistant", …}]` |
| `generation_method` | `llm_destekli_google_gemini-3.5-flash-lite` |
| `verified`, `verified_by` | Elle doğrulandıysa `true` ve doğrulayan |
| `atif_kontrol` | Atıf doğrulama sonucu (`dogrulandi`, `alinti_yok`) |
| `flags` | Yumuşak bayraklar (aşağıda) |
| `instruction_orijinal`, `baglam_eklendi`, `baglam_karakter`, `baglam_destek` | Bağlam eklenen örneklerde orijinal talimat, eklenen kesit uzunluğu, cevabın kesitte bulunma oranı |
| `kaynak_destek` | Kaynak doğrulamadan geçen tanım örneklerinde cevabın kaynak kesitte bulunma oranı |
| `source_document_orijinal` | Kaynağı temsilci karara eşlenen örneklerde orijinal karar |
| `token_count` | Talimat + cevap token sayısı (Qwen2.5 tokenizer) |

Örnek:

```json
{"id": "INS_1e1f78da", "task_type": "kapsam_disi", "source_document": "yargitay:500798000", "split": "train",
 "instruction": "Vefat eden babamdan kalan gayrimenkullerin kardeşlerim arasında paylaşımı konusunda anlaşamıyoruz, miras taksimi için ne yapmalıyım?",
 "response": "Sorunuz miras hukuku alanına girmekte olup, maalesef benim uzmanlık alanım olan tüketici hukuku kapsamı dışındadır. Bu konuda size en doğru ve kapsamlı desteği, miras hukuku alanında uzmanlaşmış bir avukat sağlayabilir. Tüketici hukuku ile ilgili (ayıplı mal, mesafeli sözleşmeler, abonelikler vb.) bir sorunuz olursa size memnuniyetle yardımcı olabilirim.",
 "messages": [{"role": "user", "content": "…"}, {"role": "assistant", "content": "…"}],
 "generation_method": "llm_destekli_google_gemini-3.5-flash-lite", "verified": false, "verified_by": null,
 "atif_kontrol": "alinti_yok", "flags": []}
```

## Uzunluklar

Karakter (medyan / %95 / maks) ve örnek başına token (talimat + cevap, Qwen2.5 tokenizer):

| Görev türü | Talimat (karakter) | Cevap (karakter) | Token medyan / %95 |
|---|---|---|---|
| durum_hak_cozum | 464 / 3.305 / 3.383 | 883 / 1.571 / 2.524 | 488 / 1.471 |
| tanim_aciklama | 110 / 3.150 / 3.321 | 348 / 488 / 635 | 164 / 1.280 |
| sure_sayi_kosul | 3.072 / 3.146 / 3.189 | 11 / 38 / 136 | 1.071 / 1.170 |
| surec_adim | 145 / 3.141 / 3.319 | 583 / 850 / 1.040 | 255 / 1.281 |
| karar_ozet | 4.293 / 6.127 / 6.163 | 392 / 535 / 653 | 1.606 / 2.360 |
| karsilastirma | 3.085 / 3.202 / 3.297 | 492 / 756 / 988 | 1.208 / 1.361 |
| kapsam_disi | 156 / 275 / 468 | 434 / 560 / 672 | 195 / 259 |
| senaryo_analiz | 3.113 / 3.334 / 3.377 | 1.488 / 2.029 / 2.649 | 1.488 / 1.831 |

Bağlam eklenen örneklerde talimat uzunluğu eklenen kaynak kesitten gelir; bu yüzden bazı kategorilerde talimat medyanı birkaç yüz, %95'lik dilimi 3.000 karakterin üstündedir. En uzun örnekler 6.000 karakterlik kesit alan karar özetleridir; bu kategoride bile örneklerin %95'i 2.360 token'ın altındadır. Cevap uzunluğu göreve göre değişir: `sure_sayi_kosul`'da birkaç kelimelik kesin cevaptan `senaryo_analiz`'deki uzun analize kadar.

## Bilinen problemler

- **Tanım ve kurgu görevlerinde hata oranı yüksek.** Elle kontrolde beş kontrolün hepsinden geçme oranı `tanim_aciklama`'da %36,4 (8 / 22), `surec_adim`'da %52,9, `durum_hak_cozum`'da %57,7, `senaryo_analiz`'de %61,1 oldu. Tanım cevaplarında model kavramı kaynak metinden değil genel bilgisinden tanımlıyor ve yer yer yanlış ayrıntı ekliyor; tanım sorusu olmayan örnekler de var (tür doğru 14 / 22). Kurgu görevlerinde model olay yazarken kaynakta olmayan hukuki sonuçlar ekliyor; süreç cevaplarında eski kararlardaki parasal sınırlar güncelmiş gibi verilmiş. Bu bulgular üzerine tanım örneklerine kaynak doğrulama, metne dayanan cevaplara bağlam ekleme uygulandı ve incelenen hatalı örneklerin hepsi çıkarıldı. Yine de bu kategorilerin elle bakılmayan örneklerinde benzer hatalar kalmış olabilir.
- **Kaynakla tutarsızlık ve otomatik kontrolün sınırı:** İncelenen örneklerin %19,7'sinde (31 / 157) cevap kaynakla tutarsızdı. Otomatik ölçü bunların yalnızca 6'sını yakalıyor (bkz. Doğrulama ve eleme, adım 5); atıf doğrulama ise yalnızca açık atıf içeren cevaplara uygulanabiliyor (örneklerin %0,8'i).
- **Yalın sayı cevaplar:** `sure_sayi_kosul` örneklerinin 375'inde cevap yalnızca sayı ya da tutardır ("10.000 TL"), 91'inde 25 karakterden kısadır. Bunlar doğru ama modele kısa cevap verme alışkanlığı kazandırabilir.
- **Üretim yönergesi gibi duran talimatlar:** 116 örnekte (`senaryo_analiz` 105, `durum_hak_cozum` 11) talimat bir kullanıcı sorusu değil, üretim yönergesidir ("Aşağıdaki hukuki metne dayanarak … senaryo kurgula"). Talimata kaynak metin eklendiği için cevaplanabilir, ama gerçek kullanıcı dilini temsil etmez.
- **Yargıtay ağırlığı:** İçerik örneklerinin %96,8'i Yargıtay kararlarından üretildi; mevzuattan üretilen örnek sayısı az (61). Kanun maddesini doğrudan soran örnekler zayıf temsil ediliyor.
- **Mahkeme dili:** Kararlardan üretilen bazı cevaplar "davacı / davalı / bozma" diliyle yazılmış. Hedef kullanıcı için ağır olabiliyor; elle kontroldeki dil hatalarının kaynağı çoğunlukla budur.
- **Alan dışı kaynaklar:** Corpus'taki alan dışı kalıntılardan (ör. tacirler arası haksız rekabet kararları, torba kanun teklifleri) üretilen örnekler sette olabilir.
- **Tek model:** Bütün örnekler tek bir LLM ile üretildi. Bu modelin üslubu ve hataları sete taşınmış olabilir.
- **Düşük isim çeşitliliği:** Senaryo örneklerinde karakter adı sık tekrar ediyor (en sık açılışlar "Senaryo: … Ahmet").
- **Hedeflerin altında kalan kategoriler:** `tanim_aciklama` 427 / 800 (−373), `karsilastirma` 255 / 400 (−145), `sure_sayi_kosul` 510 / 600 (−90), `karar_ozet` 347 / 400 (−53), `durum_hak_cozum` 962 / 1.000 (−38), `surec_adim` 386 / 400 (−14), `senaryo_analiz` 191 / 200 (−9). Toplam 3.278 / 4.000 (−722). En büyük açık, doğrulanamayan tanım örneklerinin elenmesinden gelir. Set bu hâliyle rehberin 3.000–5.000 aralığında ve doğrudan SFT'ye girebilir; hedef dağılıma yaklaşmak için eksik kategoriler istenirse kaynak metne sıkı bağlı ek üretimle güçlendirilebilir.

## Sınırlılıklar

Bu set hukuki tavsiye vermek için değil, bilgilendirme davranışı öğretmek için hazırlanmıştır. Cevaplar kaynak dokümanların indirildiği tarihteki (Ekim 2026) mevzuata dayanır; parasal sınırlar ve ceza tutarları her yıl değişir. Set yalnızca Türkçe ve yalnızca Türk tüketici hukukunu kapsar. Elle doğrulanmış örnek sayısı (133) setin küçük bir kısmıdır; geri kalanı otomatik kontrollerden geçmiş sentetik veridir ve elle kontrol örneklem düzeyinde yapılmıştır.

## Lisans ve kullanım

Bu set akademik amaçla hazırlanmıştır. Cevaplar Google Gemini (`gemini-3.5-flash-lite`) ile üretilmiştir; üretilen içeriğin kullanımı Google'ın API kullanım şartlarına tabidir. Kaynak metinler resmî metinlerdir (kaynak lisansları için bkz. `DATASET_CARD.md`). Ticari kullanım için hem kaynak lisansları hem Gemini kullanım koşulları ayrıca incelenmelidir. Kişisel veri taraması `scripts/19_pii_scan.py` ile ham instruction dosyalarında (3.476 örnek) da yapılmıştır (ayrıntı `DATASET_CARD.md`).

## Yeniden üretim

```
export API_KEY=...        # Windows: set API_KEY=...
python scripts/11_generate_instructions.py --gorev <görev> --adet <n> --seed 42    # her görev için
python scripts/24_remap_instruction_sources.py --apply
python scripts/25_verify_citations.py --apply
python scripts/26_remove_suspicious.py --apply
python scripts/28_build_instruction_dataset.py --baglam-ekle --tokenizer Qwen/Qwen2.5-7B-Instruct --kaynak-dogrula tanim_aciklama
python scripts/30_instruction_kalite_ornek.py          # elle kontrol örneklemi; reports/instruction_kalite_ornek.csv elle doldurulur
python scripts/28_build_instruction_dataset.py --baglam-ekle --tokenizer Qwen/Qwen2.5-7B-Instruct --kaynak-dogrula tanim_aciklama --elle-kontrol reports/instruction_kalite_ornek.csv --dogrulayan "Mustafa Enes Koçaslan"
python scripts/31_istatistik_raporu.py --tokenizer-etiketi "Qwen/Qwen2.5-7B-Instruct"
```

`32_atif_elenen_geri_yukle.py`, 26'nın eski sürümünün üzerine yazdığı atıf eleme listesini yedekten yeniden kurmak için kullanıldı.

LLM çıktısı deterministik olmadığı için 11 numaralı script yeniden çalıştırıldığında aynı örnekler üretilmez. Bu yüzden ham üretim dosyaları (`data/instruction/raw_*.jsonl`) saklanır; 24'ten sonraki bütün adımlar bu dosyalardan aynı sonucu verir.

## Hazırlayan

Mustafa Enes Koçaslan. Danışman: Doç. Dr. Asım Sinan Yüksel.
