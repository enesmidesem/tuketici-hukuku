# Corpus manuel kalite kontrolü

- Örneklenen doküman: 150 | doldurulmuş: 150

## Genel başarı

| Kontrol | Başarılı | Oran |
|---|---|---|
| okunabilir | 150/150 | %100,0 |
| domain | 140/150 | %93,3 |
| header_temiz | 140/150 | %93,3 |
| metadata | 123/150 | %82,0 |
| **hepsi E (örnek bazında)** | 114/150 | %76,0 |

## Kaynağa göre başarı

| Kaynak | n | okunabilir | domain | header_temiz | metadata |
|---|---|---|---|---|---|
| aym | 10 | 10/10 (%100,0) | 7/10 (%70,0) | 10/10 (%100,0) | 10/10 (%100,0) |
| higm | 8 | 8/8 (%100,0) | 8/8 (%100,0) | 0/8 (%0,0) | 0/8 (%0,0) |
| mevzuat | 11 | 11/11 (%100,0) | 11/11 (%100,0) | 11/11 (%100,0) | 0/11 (%0,0) |
| tbmm | 6 | 6/6 (%100,0) | 4/6 (%66,7) | 5/6 (%83,3) | 0/6 (%0,0) |
| yargitay_hf | 115 | 115/115 (%100,0) | 110/115 (%95,7) | 114/115 (%99,1) | 113/115 (%98,3) |

**Hata oranı %10'u aşan kaynak/kontrol:** aym/domain (%30 hata), higm/header_temiz (%100 hata), higm/metadata (%100 hata), mevzuat/metadata (%100 hata), tbmm/domain (%33 hata), tbmm/header_temiz (%17 hata), tbmm/metadata (%100 hata)  -> bu kaynak için `03_clean.py` kurallarını gözden geçir.

## Hata türleri (doküman sayısı)

- yil_eksik: 25
- alan_disi: 10
- bos_sablon_alani: 8
- url_eksik: 6
- ocr_hafif: 5
- maske_tarih_madde: 4
- subtopic_hatali: 3
- metin_sonu_artifact: 2
- kapak_yazisi: 1
- ocr_bosluk: 1
- tarih_uyumsuz: 1
- anonim_maske: 1
- yil_uyumsuz: 1
