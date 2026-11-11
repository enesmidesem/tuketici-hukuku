# Çalışma günlüğü

Tarihler `reports/*.log` dosyalarından alınmıştır.

## 13.10.2026 — Alan ve kaynak seçimi
Futbolcu scouting fikri veri toplama zorluğu yüzünden bırakıldı. Hukuk alanları karşılaştırıldı; aile ve ceza hukuku hata riski ve hassasiyet nedeniyle, iş hukuku hesaplama ağırlığı nedeniyle elendi.
Karar: Tüketici hukuku (6502). Kuralları net (süre, tutar), herkesin karşılaştığı bir alan, Türkçe veri bol.
Colab'daki ilk Yargıtay taramasının çıktıları oturum kapanınca silindi. Karar: yerel proje klasörü + Git; uzun tarama checkpoint'li olacak.
OrionCAF soru-cevap seti (259 tüketici satırı) incelendi: kaynak dokümanı yok, üretim yöntemi belirsiz, abonelik ve garanti konularında 0 örnek. Karar: instruction setine alınmadı.

## 18–19.10.2026 — Yargıtay taraması
Hugging Face `turkish-court-decisions` / `yargitay` streaming ile tarandı: 9.820.145 karar → 3.105 karar.
İlk denemedeki sorunlar ve çözümleri:
- Kanun numarası başlıktaki esas numarasında da eşleşiyordu (`2006/4077 E.`). → Yalnızca `İçtihat Metni` sonrasındaki gövdede aranıyor.
- Örneklerin çoğu 2006 kredi kartı borç yapılandırma şablonuydu. → `credit_card_amnesty_template` elemesi (58 karar).
- 2014–2016 ve 2023 yıl limitine takılıyordu. → Limit 2014 öncesi 60, sonrası 3.000.
- Eleme nedenleri kaydedilmiyordu. → Her karar için ilk başarısız kontrol sayılıyor (`reports/yargitay_scan_stats.json`).

## 19–21.10.2026 — Extraction
pdfplumber kullanıldı (`x_tolerance=1`).
`tbmm_kanun_7061`: 79 sayfanın 76'sı 150 karakterden kısa çıktı, belge taranmış görüntü. OCR akışı kurulmadı. Karar: corpus'a alınmadı, config'ten çıkarıldı.
TBMM belgelerinde kapak ve imza sayfaları `skip_first_pages` ile atlanıyor; script "GENEL GEREKÇE" sayfasıyla karşılaştırıp uyarıyor.
Çizgisiz tabloların otomatik çözümlenmesi güvenilmez çıktı. Tablo şüpheli 22 sayfa listelendi; iki kritik tablo (satış sonrası ek liste, 6502 md. 77 cezaları) elle CSV'ye aktarıldı.

## 20–21.10.2026 — Filtreleme
"6502" geçen her kararı alan tarama, esas / soruşturma numaralarını ve ceza kararlarını da getirdi.
Karar: `ceza_dairesi` (43) ve `kanun_atfi_yok` (20) kuralları eklendi. Yargıtay 3.105 → 3.042.

## 22.10.2026 — Mevzuat listesi ve instruction üretimine başlangıç
Ticaret Bakanlığı'nın üç mevzuat sayfasından 52 bağlantı çıkarıldı (`reports/mevzuat_kesif.csv`). Tüketicinin sorusuna cevap içermeyen idari metinler çıkarılarak 33 belge seçildi; ürün güvenliği ve etiketleme mevzuatı destekleyici olarak eklendi.
Instruction üretiminin ilk denemesinde `gemini-2.0-flash` modeli 404 verdi (kullanımdan kaldırılmış). Model değiştirildi; final setteki örneklerin hepsi `gemini-3.5-flash-lite` ile üretildi.
İlk atıf kontrolünde LLM'in cevaplara kaynakta olmayan kanun atıfları eklediği görüldü (1086 sayılı HUMK, 4628 sayılı Elektrik Piyasası Kanunu vb.). Karar: her cevap kaynak metne karşı doğrulanacak, doğrulanamayan çıkarılacak.

## 07–08.11.2026 — Temizlik kurallarının ölçülmesi ve düzeltilmesi
`21_check_clean_rules.py` ile kuralların gerçek veride ne sildiği ölçüldü:
- "Yargıtay" ile başlayan satırı silen kural 72 dokümanda 84 emsal karar alıntısını da siliyordu. → Yalnızca bağımsız başlık satırları siliniyor.
- TBMM'de unvan kelimelerini her yerden silen kural cümle içinde 11 kullanımı bozuyordu ("Başkan dâhil en az yedi üye"). → Yalnızca imza satırları.
- Kısa satır kuralı 33 mevzuat belgesinde 411 madde başlığını siliyordu. → `MADDE n` öncesindeki başlıklar korunuyor.
- Bazı TBMM PDF'leri cp1254 yerine Latin-1 okunmuştu (ð, ý, þ). → Kodlama düzeltmesi eklendi; final corpus'ta bozuk kodlamalı kayıt 0.
- HF veri setinde 3.105 kararın hepsi `"` ile başlıyordu. → Kaldırıldı.

## 08.11.2026 — Tekrar ayıklama yöntemi değişti
İlk sürüm LSH adaylarını doğrulamadan "yıldız kümeleme" ile eliyordu: 292 karar elendi. İncelemede elenen çiftlerin 85'inin (%29) gerçek Jaccard'ı 0,80'in altındaydı (en düşüğü 0,40) ve bunlar farklı kararlardı.
Karar: Her aday çift için gerçek Jaccard hesaplanıyor; kararlar uzundan kısaya işleniyor. Eşik 0,83: elle bakılan 30 çiftte farklı kararlar en fazla 0,823, aynı kararlar en az 0,834 çıktı. Sonuç: 238 yakın kopya, elenenlerin en düşük Jaccard'ı 0,831. Yeniden incelenen 30 çiftin 30'u da (eşiğe en yakın 5 sınır çifti dahil) aynı karar ya da aynı gerekçeli seri dava kararı.

## 08.11.2026 — Split ve chunk
`tbmm_kanun_6502_orijinal` (~243 bin token) validation'a düşünce validation token'larının %44'ünü oluşturuyordu. Karar: 300.000 karakterden uzun belgeler zorunlu train.
Kaynaklar ayrı ayrı bölündü; az belgeli kaynakların da validation ve test kümelerinde temsilcisi var.
28.000 token'ı aşan 6 belge MADDE / paragraf sınırlarından 19 parçaya bölündü. Bölme split'ten sonra yapıldığı için parçalar aynı kümede kalıyor.

## 22.10–10.11.2026 — Instruction üretimi
8 görev türü, hedef toplam 4.000. Ham üretim 3.476 örnek.
2014 öncesi kararlar kaynak olarak kullanılmadı (4077 dönemi, yürürlükte değil). Üretim sırasında aynı talimatın tekrarı engellendi.

## 11.11.2026 — Metadata, kişisel veri ve instruction derlemesi
- Metadata zenginleştirildi (Qwen2.5 tokenizer ile token_count, langdetect, alt konu). Alt konu elle kontrolü: 48/60.
- Kişisel veri taraması: 1 telefon ve 1 hesap numarası maskelendi, diğer eşleşmeler yanlış alarm. 30 Yargıtay kararında isim yok.
- Instruction seti ilk kez bağlam eklenmeden derlenmişti: 899 örnek var olmayan bir metne gönderme yapıyordu ("Bu kararı özetle" ama karar yok). Karar: `--baglam-ekle` ile yeniden derlendi. Regex ikinci derlemede hâlâ yaklaşık 270 karar özetini kaçırıyordu ("Kararın konusunu özetle" gibi kalıplar). Karar: karar özeti örneklerine talimatın ifadesine bakmadan her zaman metin ekleniyor. Sonuç (son derleme): 1.461 örneğe bağlam eklendi, cevabı kaynak kesitte desteklenmeyen 108 örnek elendi.
- Elle kalite kontrolü: corpus 150 doküman (dört kontrolün hepsinden geçen %76; Yargıtay'da %93), instruction 180 örnek (beş kontrolün hepsinden geçen %73,9).
- Tanım örneklerinde hata oranı yüksek çıktı (8 / 22 geçti): cevaplar kaynak yerine modelin genel bilgisine dayanıyor, bazıları kullanıcının görmediği metne "Metindeki olayda…" diye gönderme yapıyor. Karar: (1) cevabı metne dayanan örneklere de kaynak kesit eklenir, desteklenmeyen elenir; (2) bağlamsız tanım cevapları kaynak kesite karşı doğrulanır (`--kaynak-dogrula tanim_aciklama`).
- Otomatik kaynak ölçüsü elle kontrolle karşılaştırıldı (157 örnek): doğru örneklerin 2'sini eliyor, tutarsız 31 örneğin 6'sını yakalıyor. İlk ayarda durum_hak_cozum'da doğru 20 örneğin 8'ini eliyordu. Karar: olay kurgulayan görevlerde (durum_hak_cozum, senaryo_analiz) eşik %25, sayı kontrolü yok; 6502 / 4077 kanun numarası sayı kontrolünden çıkarıldı.
- 26_remove_suspicious.py eleme listesini her çalıştırmada (DRY-RUN'da bile) baştan yazıyordu; 35 örneklik atıf eleme listesi silinmişti. Script kaydı artık ekleyerek tutuyor; liste yedekten geri kuruldu (32_atif_elenen_geri_yukle.py).
- Elle kontrolde hatalı 47 örnek çıkarıldı, 133'ü `verified = true`.
- Final Instruction Dataset: 3.511 ham üretimden 3.278 örnek (train 2.933 / validation 149 / test 196).
- v1.0 vize teslimi.
