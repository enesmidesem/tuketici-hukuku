# Instruction manuel kalite kontrolü (ilk ölçüm)

- Örneklenen: 180 | doldurulmuş: 150
- UYARI: 30 satırda E/H/- dışında ya da boş değer var, hesaba katılmadı. İlk 5: ['INS_bf668c27', 'INS_9093929d', 'INS_d7cb3a1e', 'INS_56fa2aab', 'INS_e7441de3']

## Genel başarı

| Kontrol | Başarılı | Oran |
|---|---|---|
| talimat_anlasilir | 143/150 | %95,3 |
| cevap_karsiliyor | 139/150 | %92,7 |
| kaynakla_tutarli | 114/127 | %89,8 |
| tur_dogru | 149/150 | %99,3 |
| dil_uygun | 139/150 | %92,7 |
| **hepsi E (örnek bazında)** | 123/150 | %82,0 |

## Kategoriye göre başarı

| Kategori | n | talimat_anlasilir | cevap_karsiliyor | kaynakla_tutarli | tur_dogru | dil_uygun |
|---|---|---|---|---|---|---|
| durum_hak_cozum | 26 | 24/26 (%92,3) | 21/26 (%80,8) | 20/26 (%76,9) | 26/26 (%100,0) | 19/26 (%73,1) |
| kapsam_disi | 23 | 23/23 (%100,0) | 23/23 (%100,0) | - | 23/23 (%100,0) | 23/23 (%100,0) |
| karar_ozet | 18 | 18/18 (%100,0) | 17/18 (%94,4) | 18/18 (%100,0) | 17/18 (%94,4) | 17/18 (%94,4) |
| karsilastirma | 13 | 13/13 (%100,0) | 13/13 (%100,0) | 11/13 (%84,6) | 13/13 (%100,0) | 12/13 (%92,3) |
| senaryo_analiz | 18 | 14/18 (%77,8) | 14/18 (%77,8) | 14/18 (%77,8) | 18/18 (%100,0) | 17/18 (%94,4) |
| sure_sayi_kosul | 43 | 42/43 (%97,7) | 43/43 (%100,0) | 43/43 (%100,0) | 43/43 (%100,0) | 42/43 (%97,7) |
| surec_adim | 9 | 9/9 (%100,0) | 8/9 (%88,9) | 8/9 (%88,9) | 9/9 (%100,0) | 9/9 (%100,0) |

**Hata oranı %10'u aşan kategori/kontrol:** durum_hak_cozum/cevap_karsiliyor (%19 hata), durum_hak_cozum/kaynakla_tutarli (%23 hata), durum_hak_cozum/dil_uygun (%27 hata), karsilastirma/kaynakla_tutarli (%15 hata), senaryo_analiz/talimat_anlasilir (%22 hata), senaryo_analiz/cevap_karsiliyor (%22 hata), senaryo_analiz/kaynakla_tutarli (%22 hata), surec_adim/cevap_karsiliyor (%11 hata), surec_adim/kaynakla_tutarli (%11 hata)  -> bu kategorinin tamamını gözden geçir (rehber kuralı).

## Hata türleri (örnek sayısı)

- kaynakla_celisiyor: 13
- bozuk_dil: 11
- talimati_karsilamiyor: 11
- belirsiz_talimat: 7
- yanlis_tur: 1

## En az bir H alan örnekler (27)

Silinecekler/düzeltilecekler için id listesi: INS_1a522c56, INS_6f2b6ce5, INS_9f9ee66c, INS_183b8860, INS_6b436e46, INS_9d5a5775, INS_78886535, INS_ebe17a2d, INS_d3498059, INS_240d8743, INS_9f44028f, INS_87ca5cb5, INS_528b6c68, INS_2e8669d1, INS_5ea8bfd1, INS_de577742, INS_063c512e, INS_13ad2c04, INS_ca76238b, INS_aa5025ae, INS_d02722af, INS_8eff86a9, INS_c482e228, INS_8fa5453d, INS_caf33ada, INS_b19f1e5c, INS_6fb5fed1
