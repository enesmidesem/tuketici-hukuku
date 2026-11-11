# Instruction Dataset v1.0: istatistik raporu

- Ham örnek: 3476 | elenen: 198 | **final: 3278**
- Elenme nedenleri: baglam_destek_dusuk: 95, elle_kontrol_hatali: 47, kaynak_destek_dusuk: 41, baglam_sayi_yok: 13, talimat_kaynak_tekrar: 2
- Split (örnek): train 2933 / validation 149 / test 196
- Kaynak doküman: 1120 (train 1010 / validation 46 / test 64); corpus'ta olmadığı için hash ile atananlar: 0

## Kategori dağılımı

| Kategori | Train | Val | Test | Toplam | % | Hedef | Kalan |
|---|---|---|---|---|---|---|---|
| durum_hak_cozum | 859 | 43 | 60 | 962 | 29.3 | 1000 | 38 |
| kapsam_disi | 188 | 5 | 7 | 200 | 6.1 | 200 | 0 |
| karar_ozet | 312 | 18 | 17 | 347 | 10.6 | 400 | 53 |
| karsilastirma | 224 | 14 | 17 | 255 | 7.8 | 400 | 145 |
| senaryo_analiz | 180 | 4 | 7 | 191 | 5.8 | 200 | 9 |
| sure_sayi_kosul | 453 | 25 | 32 | 510 | 15.6 | 600 | 90 |
| surec_adim | 341 | 19 | 26 | 386 | 11.8 | 400 | 14 |
| tanim_aciklama | 376 | 21 | 30 | 427 | 13.0 | 800 | 373 |

En büyük kategori toplamın %29.3'i.

## Otomatik bayraklar (kategoriye göre örnek sayısı)

- **baglam_bagimli**: 1461 (sure_sayi_kosul: 419, karar_ozet: 347, karsilastirma: 196, durum_hak_cozum: 171, tanim_aciklama: 168, senaryo_analiz: 126, surec_adim: 34)
- **cok_kisa_cevap**: 91 (sure_sayi_kosul: 91)
- **meta_talimat**: 116 (senaryo_analiz: 105, durum_hak_cozum: 11)
- **yalin_sayi_cevap**: 375 (sure_sayi_kosul: 375)

## Bağlam ekleme (--baglam-ekle)

- Bağlam bağımlı örneğe kaynak dokümanın ilk 3000 karakteri eklendi; cevap kesitte desteklenmeyenler elendi (kök kapsama < 0.5, üretken görevlerde < 0.25; sayılı cevaplarda sayı kesitte yoksa).
- durum_hak_cozum: eklenen 171, elenen 0
- karar_ozet: eklenen 347, elenen 0
- karsilastirma: eklenen 196, elenen 47
- senaryo_analiz: eklenen 126, elenen 0
- sure_sayi_kosul: eklenen 419, elenen 5
- surec_adim: eklenen 34, elenen 6
- tanim_aciklama: eklenen 168, elenen 50
- Eklenenlerde kök kapsama medyanı: 0.80

## Kaynak doğrulama (--kaynak-dogrula, bağlam eklenmeyen örnekler)

- Cevap, üretimde modele verilen kaynak kesitine (ilk 3000 karakter) karşı ölçüldü; cevaptaki 2+ haneli sayı kesitte yoksa ya da kök kapsama < 0.5 ise elendi.
- tanim_aciklama: geçen 259, elenen 41

## Otomatik kaynak desteği ile elle kontrolün karşılaştırması

Elle bakılan örneklerde (kapsam_disi hariç) `kaynakla_tutarli` işareti ile otomatik ölçünün kararı (`reports/instruction_destek_dogrulama.csv`):

| Elle \ Otomatik | geçer | elenir |
|---|---|---|
| E | 124 | 2 |
| H | 25 | 6 |
- durum_hak_cozum: E→geçer 20, E→elenir 0, H→geçer 6, H→elenir 0
- karar_ozet: E→geçer 18, E→elenir 0, H→geçer 0, H→elenir 0
- karsilastirma: E→geçer 11, E→elenir 0, H→geçer 1, H→elenir 1
- senaryo_analiz: E→geçer 14, E→elenir 0, H→geçer 4, H→elenir 0
- sure_sayi_kosul: E→geçer 43, E→elenir 0, H→geçer 0, H→elenir 0
- surec_adim: E→geçer 10, E→elenir 0, H→geçer 5, H→elenir 2
- tanim_aciklama: E→geçer 8, E→elenir 2, H→geçer 9, H→elenir 3

## Uzunluk (karakter; medyan / p95 / maks)

| Kategori | Talimat | Cevap | Token (medyan / p95) |
|---|---|---|---|
| durum_hak_cozum | 464 / 3305 / 3383 | 883 / 1571 / 2524 | 488 / 1471 |
| kapsam_disi | 156 / 275 / 468 | 434 / 560 / 672 | 195 / 259 |
| karar_ozet | 4293 / 6127 / 6163 | 392 / 535 / 653 | 1606 / 2360 |
| karsilastirma | 3085 / 3202 / 3297 | 492 / 756 / 988 | 1208 / 1361 |
| senaryo_analiz | 3113 / 3334 / 3377 | 1488 / 2029 / 2649 | 1488 / 1831 |
| sure_sayi_kosul | 3072 / 3146 / 3189 | 11 / 38 / 136 | 1071 / 1170 |
| surec_adim | 146 / 3141 / 3319 | 583 / 850 / 1040 | 255 / 1281 |
| tanim_aciklama | 110 / 3150 / 3321 | 348 / 488 / 635 | 164 / 1280 |

## Cevap şablonu çeşitliliği (her kategoride en sık 5 başlangıç: ilk 6 kelime)

- **durum_hak_cozum** (962 örnek, en sık açılış %2): “6502 sayılı Tüketicinin Korunması Hakkında Kanun” x19 | “6502 sayılı Tüketicinin Korunması Hakkında Kanun'un” x15 | “Yaşadığınız bu durum, 6502 sayılı Tüketicinin” x14
- **kapsam_disi** (200 örnek, en sık açılış %3): “Merhaba! Yaşadığınız bu durum için üzgünüm” x6 | “Sorunuz miras hukuku alanına girmektedir ve” x3 | “Yaşadığınız bu zor durum için çok” x3
- **karar_ozet** (347 örnek, en sık açılış %1): “Davacı elektrik dağıtım şirketi, Tüketici Hakem” x3 | “Davacı, devre mülk sözleşmelerinin iptali, ödenen” x2 | “Davacı, tüketici hakem heyeti kararının iptali” x2
- **karsilastirma** (255 örnek, en sık açılış %2): “Açık ayıp, malın teslimi tarihinden itibaren” x4 | “İlk Derece Mahkemesi, uyuşmazlığın ilk kez” x4 | “Eksik iş, yapılması gerektiği halde hiç” x4
- **senaryo_analiz** (191 örnek, en sık açılış %3): “Senaryo: Emekli bir tüketici olan Ahmet” x5 | “Senaryo: Tüketici Ahmet Bey, meskeninde kullandığı” x3 | “Senaryo: Genç bir öğrenci olan Ahmet,” x3
- **sure_sayi_kosul** (510 örnek, en sık açılış %1): “10.000 TL” x4 | “18.000,00 TL” x4 | “7/11/2013 tarihli ve 6502 sayılı Tüketicinin” x4
- **surec_adim** (386 örnek, en sık açılış %2): “1. Bölge Adliye Mahkemesi kararının tebliğ” x8 | “1. 6502 sayılı Tüketicinin Korunması Hakkında” x5 | “1. Kararın tebliğ edilmesini takiben yasal” x4
- **tanim_aciklama** (427 örnek, en sık açılış %4): “Tüketici, bir mal veya hizmeti ticari” x15 | “Tüketici, ticari veya mesleki olmayan amaçlarla” x9 | “6502 sayılı Tüketicinin Korunması Hakkında Kanun'a” x3

## En sık tekrar eden talimatlar

- x4: “metinde geçen ilk derece mahkemesi ile bölge adliye mahkemesi arasındaki fark nedir”

## Kaynak dokümana göre örnek sayısı

- Doküman başına örnek: medyan 2, maks 14
- En çok örnek üreten 5 doküman: yargitay:127309000 (14), yargitay:549128200 (13), yargitay:189909500 (13), yargitay:103613000 (13), yargitay:293467800 (12)
- Kaynak türüne göre örnek: yargitay: 3175, mevzuat: 64, tbmm: 21, aym: 12, higm: 6

## Üretim yöntemi ve doğrulama

- llm_destekli_google_gemini-3.5-flash-lite: 3278
- Elle doğrulanmış (verified=true): 133
- Atıf kontrolü durumu: alinti_yok: 3252, dogrulandi: 26
