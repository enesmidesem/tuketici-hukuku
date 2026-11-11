# Yakın kopya çiftleri: elle inceleme

30 çift: en düşük benzerlikli 5 sınır çifti + rastgele (seed=42). A = elenen karar, B = tutulan karar.

## Çift 1: Jaccard 0.831

- A (elenen): `yargitay:88256800` (5876 kar.)
- B (tutulan): `yargitay:88257900` (5900 kar.)

**A başı:** MAHKEMESİ : İSKENDERUN 3. ASLİYE HUKUK MAHKEMESİ TARİHİ : 06/11/2012 NUMARASI : 2012/550-2012/356 Taraflar arasında görülen tüketici hakem heyeti kararına itiraz davasının yapılan muhakemesi sonunda mahalli mahkemece verilen hüküm davacı vekili taraf

**B başı:** MAHKEMESİ : İSKENDERUN 3. ASLİYE HUKUK(TÜKETİCİ) MAHKEMESİ TARİHİ : 06/11/2012 NUMARASI : 2012/552-2012/358 Taraflar arasında görülen tüketici hakem heyeti kararının iptali davasının yapılan muhakemesi sonunda mahalli mahkemece verilen hüküm davacı v

**Farklı kısımlar:**

- (replace) ...MAHKEMESİ : İSKENDERUN 3. ASLİYE **[A: HUKUK]** **[B: HUKUK(TÜKETİCİ)]**
- (replace) ...MAHKEMESİ TARİHİ : 06/11/2012 NUMARASI : **[A: 2012/550-2012/356]** **[B: 2012/552-2012/358]**
- (replace) ...Taraflar arasında görülen tüketici hakem heyeti **[A: kararına itiraz]** **[B: kararının iptali]**

---

## Çift 2: Jaccard 0.832

- A (elenen): `yargitay:292720700` (11752 kar.)
- B (tutulan): `yargitay:292708700` (12360 kar.)

**A başı:** MAHKEMESİ :ASLİYE HUKUK(TÜKETİCİ) MAHKEMESİ Taraflar arasında görülen Tüketici Hakem Heyeti Kararının iptali davasının yapılan muhakemesi sonucunda verilen hüküm davacı vekili tarafından temyiz edilmiştir. Mahkemece verilen ek karar ile esas kararın 

**B başı:** MAHKEMESİ :ASLİYE HUKUK (TÜKETİCİ) MAHKEMESİ Taraflar arasında görülen Tüketici Hakem Heyeti Kararının iptali davasının yapılan muhakemesi sonucunda verilen hüküm davacı vekili tarafından temyiz edilmiştir. Mahkemece verilen ek karar ile esas kararın

**Farklı kısımlar:**

- (replace) ...MAHKEMESİ :ASLİYE **[A: HUKUK(TÜKETİCİ)]** **[B: HUKUK (TÜKETİCİ)]**
- (delete) ...red kararını temyiz etmiştir. Davacı vekili **[A: dava]** **[B: ]**
- (replace) ...Davacı vekili dava dilekçesinde; davalı tüketici **[A: ...'in]** **[B: ...'ın]**

---

## Çift 3: Jaccard 0.833

- A (elenen): `yargitay:176808600` (5044 kar.)
- B (tutulan): `yargitay:176455000` (5067 kar.)

**A başı:** MAHKEMESİ :Tüketici Mahkemesi Taraflar arasındaki alacak davasının yapılan yargılaması sonunda ilamda yazılı nedenlerden dolayı davanın reddine yönelik olarak verilen hükmün davacı avukatınca duruşmalı olarak temyiz edilmesi üzerine ilgililere çağrı 

**B başı:** MAHKEMESİ :Tüketici Mahkemesi Taraflar arasındaki alacak davasının yapılan yargılaması sonunda ilamda yazılı nedenlerden dolayı davanın reddine yönelik olarak verilen hükmün davacı avukatınca duruşmalı olarak temyiz edilmesi üzerine ilgililere çağrı 

**Farklı kısımlar:**

- (replace) ...gönderilmişti. Belli günde davacılar vekili avukat **[A: ...ile davalı ...vekili]** **[B: ..ile davalı.. vekili]**
- (replace) ...avukat ...ile davalı ...vekili avukat ...'un **[A: gelmeleriyle]** **[B: gelmiş olmalarıyla]**
- (replace) ...incelendi, gereği konuşulup düşünüldü. KARAR Davacı, **[A: 24.03.2002]** **[B: 18.02.2002]**

---

## Çift 4: Jaccard 0.833

- A (elenen): `yargitay:179951900` (6038 kar.)
- B (tutulan): `yargitay:179972500` (6143 kar.)

**A başı:** MAHKEMESİ :Tüketici Mahkemesi Taraflar arasındaki ayıplı mal davasının yapılan yargılaması sonunda ilamda yazılı nedenlerden dolayı davanın reddine yönelik olarak verilen hükmün davacı avukatınca duruşmalı olarak temyiz edilmesi üzerine ilgililere ça

**B başı:** MAHKEMESİ :Tüketici Mahkemesi Taraflar arasındaki ayıplı mal davasının yapılan yargılaması sonunda ilamda yazılı nedenlerden dolayı davanın reddine yönelik olarak verilen hükmün davacı avukatınca duruşmalı olarak temyiz edilmesi üzerine ilgililere ça

**Farklı kısımlar:**

- (replace) ...incelendi, gereği konuşulup düşünüldü. KARAR Davacı, **[A: davalıdan...]** **[B: davalıdan .kat, 32]**
- (replace) ...davalıdan tahsilini istemiş, ıslah dilekçesiyle talebini **[A: 25.000TL'ye]** **[B: 13.530TL'ye]**
- (replace) ...davanın reddini dilemiştir. Mahkemece, dava konusu **[A: gayrimenkulün satış sözleşmesinin dosyada bulunmadığı]** **[B: gayrimekulün 1.5.2000 tarihli sözlşeme ile satın alındığı]**

---

## Çift 5: Jaccard 0.834

- A (elenen): `yargitay:239909100` (8710 kar.)
- B (tutulan): `yargitay:239890800` (8846 kar.)

**A başı:** MAHKEMESİ :Tüketici Mahkemesi Taraflar arasındaki tazminat davasının yapılan yargılaması sonunda ilamda yazılı nedenlerden dolayı davanın reddine yönelik olarak verilen hükmün taraflar avukatınca duruşmalı olarak temyiz edilmesi üzerine ilgililere ça

**B başı:** MAHKEMESİ :Tüketici Mahkemesi Taraflar arasındaki tazminat davasının yapılan yargılaması sonunda ilamda yazılı nedenlerden dolayı davanın reddine yönelik olarak verilen hükmün davacı avukatınca duruşmalı davalı avukatınca duruşmasız olarak temyiz edi

**Farklı kısımlar:**

- (replace) ...davanın reddine yönelik olarak verilen hükmün **[A: taraflar]** **[B: davacı]**
- (insert) ...olarak verilen hükmün taraflar avukatınca duruşmalı **[A: ]** **[B: davalı avukatınca duruşmasız]**
- (insert) ...ilgililere çağrı kağıdı gönderilmişti. Belli günde **[A: ]** **[B: temyiz eden]**

---

## Çift 6: Jaccard 0.914

- A (elenen): `yargitay:328512100` (9921 kar.)
- B (tutulan): `yargitay:328998900` (9941 kar.)

**A başı:** MAHKEMESİ :Asliye Hukuk Mahkemesi (Tüketici Mahkemesi Sıfatıyla ) Taraflar arasındaki “tazminat” davasından dolayı yapılan yargılama sonunda; Mengen Asliye Hukuk (Tüketici Mahkemesi Sıfatıyla) Mahkemesince davanın reddine dair verilen 13.02.2014 gün 

**B başı:** MAHKEMESİ :Asliye Hukuk Mahkemesi ( Tüketici Mahkemesi Sıfatıyla ) Taraflar arasındaki “tazminat” davasından dolayı yapılan yargılama sonunda; Mengen Asliye Hukuk (Tüketici Mahkemesi Sıfatıyla) Mahkemesince davanın reddine dair verilen 13.02.2014 gün

**Farklı kısımlar:**

- (replace) ...MAHKEMESİ :Asliye Hukuk Mahkemesi **[A: (Tüketici]** **[B: ( Tüketici]**
- (replace) ...reddine dair verilen 13.02.2014 gün ve **[A: E:2013/125, K:2014/35]** **[B: E:2013/143, K:2014/53]**
- (replace) ...13. Hukuk Dairesinin 30.6.2014 gün ve **[A: E:2014/23437, K:2014/22259]** **[B: E:2014/23564, K:2014/21977]**

---

## Çift 7: Jaccard 0.849

- A (elenen): `yargitay:294045200` (10317 kar.)
- B (tutulan): `yargitay:294247200` (10422 kar.)

**A başı:** MAHKEMESİ :ASLİYE HUKUK(TÜKETİCİ) MAHKEMESİ Taraflar arasında görülen, Tüketici Sorunları Hakem Heyeti kararına itiraz davasının yapılan yargılaması sonunda, mahalli mahkemece verilen hüküm davacı tarafından süresinde temyiz edilmiştir. Temyiz istemi

**B başı:** MAHKEMESİ :ASLİYE HUKUK (TÜKETİCİ) MAHKEMESİ Taraflar arasında görülen, Tüketici Sorunları Hakem Heyeti kararına itiraz davasının yapılan yargılaması sonunda, mahalli mahkemece verilen hüküm davacı vekili tarafından süresinde temyiz edilmiştir. Temyi

**Farklı kısımlar:**

- (replace) ...MAHKEMESİ :ASLİYE **[A: HUKUK(TÜKETİCİ)]** **[B: HUKUK (TÜKETİCİ)]**
- (insert) ...sonunda, mahalli mahkemece verilen hüküm davacı **[A: ]** **[B: vekili]**
- (replace) ...bütün kağıtlar okunup gereği düşünüldü: Davacı **[A: vekili; Erzin Tüketici Sorunları]** **[B: vekili dilekçesinde;]**

---

## Çift 8: Jaccard 0.837

- A (elenen): `yargitay:207328400` (6230 kar.)
- B (tutulan): `yargitay:207331900` (6300 kar.)

**A başı:** MAHKEMESİ :TÜKETİCİ MAHKEMESİ Taraflar arasındaki Tüketici Hakem Heyeti Kararının İptali davasının mahkemece yapılan yargılaması sonucunda, davanın reddine yönelik olarak verilen hükmün, süresi içinde davacı vekili tarafından temyiz edilmesi üzerine;

**B başı:** MAHKEMESİ :TÜKETİCİ MAHKEMESİ Taraflar arasındaki Tüketici Sorunları Hakem Heyeti Kararının İptali davasının mahkemece yapılan yargılaması sonucunda, davanın reddine yönelik olarak verilen hükmün, süresi içinde davacı vekili tarafından temyiz edilmes

**Farklı kısımlar:**

- (insert) ...MAHKEMESİ :TÜKETİCİ MAHKEMESİ Taraflar arasındaki Tüketici **[A: ]** **[B: Sorunları]**
- (replace) ...hizmeti ve iletim bedellerinin iadesi için **[A: ... Tüketici]** **[B: ...Tüketici]**
- (replace) ...iadesi istenilen bedellerle ilgili düzenleme yetkisinin **[A: .. Düzenleme]** **[B: ....]**

---

## Çift 9: Jaccard 0.922

- A (elenen): `yargitay:328539600` (9923 kar.)
- B (tutulan): `yargitay:328998900` (9941 kar.)

**A başı:** MAHKEMESİ :Asliye Hukuk Mahkemesi ( Tüketici Mahkemesi Sıfatıyla ) Taraflar arasındaki “tazminat” davasından dolayı yapılan yargılama sonunda; Mengen Asliye Hukuk (Tüketici Mahkemesi Sıfatıyla) Mahkemesince davanın reddine dair verilen 13.02.2014 gün

**B başı:** MAHKEMESİ :Asliye Hukuk Mahkemesi ( Tüketici Mahkemesi Sıfatıyla ) Taraflar arasındaki “tazminat” davasından dolayı yapılan yargılama sonunda; Mengen Asliye Hukuk (Tüketici Mahkemesi Sıfatıyla) Mahkemesince davanın reddine dair verilen 13.02.2014 gün

**Farklı kısımlar:**

- (replace) ...reddine dair verilen 13.02.2014 gün ve **[A: E:2013/160 K:2014/70]** **[B: E:2013/143, K:2014/53]**
- (replace) ...13. Hukuk Dairesinin 30.6.2014 gün ve **[A: E:2014/23496, K:2014/22265]** **[B: E:2014/23564, K:2014/21977]**
- (replace) ...ve E:2014/23496, K:2014/22265 sayılı ilamı ile; **[A: (...Davacı,]** **[B: "...Davacı,]**

---

## Çift 10: Jaccard 0.862

- A (elenen): `yargitay:142556400` (4699 kar.)
- B (tutulan): `yargitay:140975300` (4699 kar.)

**A başı:** MAHKEMESİ : PINARHİSAR ASLİYE HUKUK (TÜKETİCİ) MAHKEMESİ TARİHİ : 05/11/2013 NUMARASI : 2013/71-2013/190 Taraflar arasındaki tüketici hakem heyeti kararının iptali davasının mahkemece yapılan yargılaması sonucunda, davanın kabulüne yönelik olarak ver

**B başı:** MAHKEMESİ : PINARHİSAR ASLİYE HUKUK(TÜKETİCİ) MAHKEMESİ TARİHİ : 13/12/2013 NUMARASI : 2013/67-2013/244 Taraflar arasındaki Tüketici Hakem Heyeti Kararının İptali davasının mahkemece yapılan yargılaması sonucunda, davanın kabulüne yönelik olarak veri

**Farklı kısımlar:**

- (replace) ...MAHKEMESİ : PINARHİSAR ASLİYE **[A: HUKUK (TÜKETİCİ)]** **[B: HUKUK(TÜKETİCİ)]**
- (replace) ...ASLİYE HUKUK (TÜKETİCİ) MAHKEMESİ TARİHİ : **[A: 05/11/2013]** **[B: 13/12/2013]**
- (replace) ...MAHKEMESİ TARİHİ : 05/11/2013 NUMARASI : **[A: 2013/71-2013/190]** **[B: 2013/67-2013/244]**

---

## Çift 11: Jaccard 0.858

- A (elenen): `yargitay:291538900` (14213 kar.)
- B (tutulan): `yargitay:292275600` (14329 kar.)

**A başı:** MAHKEMESİ :ASLİYE ... (TÜKETİCİ) MAHKEMESİ Taraflar arasında görülen ... Heyeti Kararının iptali davasının yapılan muhakemesi sonucunda verilen hüküm davacı vekili tarafından temyiz edilmiştir. Mahkemece verilen ek karar ile esas kararın kesin olarak

**B başı:** MAHKEMESİ :ASLİYE ...(TÜKETİCİ) MAHKEMESİ Taraflar arasında görülen ... Heyeti Kararının iptali davasının yapılan muhakemesi sonucunda verilen hüküm davacı vekili tarafından temyiz edilmiştir. Mahkemece verilen ek karar ile esas kararın kesin olarak 

**Farklı kısımlar:**

- (replace) ...MAHKEMESİ :ASLİYE **[A: ... (TÜKETİCİ)]** **[B: ...(TÜKETİCİ)]**
- (insert) ...hükümle birlikte red kararını temyiz etmiştir. **[A: ]** **[B: Temyiz isteminin süresi içinde olduğu anlaşıldıktan sonra dosyadaki bütün kağıtlar okunup gereği düşünüldü:]**
- (replace) ...Sorunları İl Hakem Heyeti Başkanlığı tarafından, **[A: “Tüketicinin]** **[B: tüketicinin]**

---

## Çift 12: Jaccard 0.857

- A (elenen): `yargitay:103207400` (6888 kar.)
- B (tutulan): `yargitay:103232900` (6928 kar.)

**A başı:** MAHKEMESİ : İstanbul 3. Tüketici Mahkemesi TARİHİ : 29/11/2013 NUMARASI : 2013/158-2013/1630 Taraflar arasındaki tazminat davasının yapılan yargılaması sonunda ilamda yazılı nedenlerden dolayı davanın kısmen kabulüne kısmen reddine yönelik olarak ver

**B başı:** MAHKEMESİ : İstanbul 3. Tüketici Mahkemesi TARİHİ : 29/11/2013 NUMARASI : 2013/160-2013/1631 Taraflar arasındaki alacak davasının yapılan yargılaması sonunda ilamda yazılı nedenlerden dolayı davanın kabulüne yönelik olarak verilen hükmün süresi içind

**Farklı kısımlar:**

- (replace) ...Mahkemesi TARİHİ : 29/11/2013 NUMARASI : **[A: 2013/158-2013/1630]** **[B: 2013/160-2013/1631]**
- (replace) ...29/11/2013 NUMARASI : 2013/158-2013/1630 Taraflar arasındaki **[A: tazminat]** **[B: alacak]**
- (delete) ...sonunda ilamda yazılı nedenlerden dolayı davanın **[A: kısmen]** **[B: ]**

---

## Çift 13: Jaccard 0.849

- A (elenen): `yargitay:294250900` (10315 kar.)
- B (tutulan): `yargitay:294247200` (10422 kar.)

**A başı:** MAHKEMESİ :ASLİYE HUKUK(TÜKETİCİ) MAHKEMESİ Taraflar arasında görülen, Tüketici Sorunları Hakem Heyeti kararına itiraz davasının yapılan yargılaması sonunda, mahalli mahkemece verilen hüküm davacı tarafından süresinde temyiz edilmiştir. Temyiz istemi

**B başı:** MAHKEMESİ :ASLİYE HUKUK (TÜKETİCİ) MAHKEMESİ Taraflar arasında görülen, Tüketici Sorunları Hakem Heyeti kararına itiraz davasının yapılan yargılaması sonunda, mahalli mahkemece verilen hüküm davacı vekili tarafından süresinde temyiz edilmiştir. Temyi

**Farklı kısımlar:**

- (replace) ...MAHKEMESİ :ASLİYE **[A: HUKUK(TÜKETİCİ)]** **[B: HUKUK (TÜKETİCİ)]**
- (insert) ...sonunda, mahalli mahkemece verilen hüküm davacı **[A: ]** **[B: vekili]**
- (replace) ...bütün kağıtlar okunup gereği düşünüldü: Davacı **[A: vekili; ... Tüketici Sorunları]** **[B: vekili dilekçesinde;]**

---

## Çift 14: Jaccard 0.921

- A (elenen): `yargitay:146712200` (10961 kar.)
- B (tutulan): `yargitay:207194700` (10980 kar.)

**A başı:** MAHKEMESİ : VAN 3. ASLİYE HUKUK MAHKEMESİ TARİHİ : 22/10/2013 NUMARASI : 2012/70-2013/410 Taraflar arasındaki alacak davasının mahkemece yapılan yargılaması sonucunda, davanın reddine yönelik olarak verilen hükmün, süresi içinde davacı vekili tarafın

**B başı:** MAHKEMESİ :TİCARET MAHKEMESİ Taraflar arasındaki alacak davasının mahkemece yapılan yargılaması sonucunda, davanın reddine yönelik olarak verilen hükmün, süresi içinde davacı vekili tarafından temyiz edilmesi üzerine; temyiz dilekçesinin kabulüne kar

**Farklı kısımlar:**

- (replace) ...MAHKEMESİ **[A: : VAN 3. ASLİYE HUKUK]** **[B: :TİCARET]**
- (delete) ...: VAN 3. ASLİYE HUKUK MAHKEMESİ **[A: TARİHİ : 22/10/2013 NUMARASI : 2012/70-2013/410]** **[B: ]**
- (replace) ...elektrik meblağı yanında tahsil olunan K/K, **[A: iletim bedeli, PSH bedeli]** **[B: iletim, dağıtım]**

---

## Çift 15: Jaccard 0.849

- A (elenen): `yargitay:753737200` (9699 kar.)
- B (tutulan): `yargitay:753495800` (9962 kar.)

**A başı:** MAHKEMESİ :Tüketici Mahkemesi Taraflar arasındaki tazminat davasının yapılan yargılaması sonunda ilamda yazılı nedenlerden dolayı davanın reddine yönelik olarak verilen hükmün süresi içinde davacı avukatınca temyiz edilmesi üzerine dosya incelendi ge

**B başı:** MAHKEMESİ :Tüketici Mahkemesi Taraflar arasındaki tazminat davasının yapılan yargılaması sonunda ilamda yazılı nedenlerden dolayı davanın reddine yönelik olarak verilen hükmün süresi içinde davacı avukatınca temyiz edilmesi üzerine dosya incelendi ge

**Farklı kısımlar:**

- (insert) ...R A R Davacı, “ ... **[A: ]** **[B: Olympiakent]**
- (replace) ...“ adıyla bilinen projede yer alan **[A: 1.Bölge, E 2 blokta]** **[B: 5.Bölge, H-6 Blokta]**
- (replace) ...TOKİ adına vekaleten davalı ... A.Ş.’den **[A: 107.080-TL bedelle 27/04/2004]** **[B: 141.160-TL bedelle, 16/06/2004]**

---

## Çift 16: Jaccard 0.916

- A (elenen): `yargitay:328531800` (9914 kar.)
- B (tutulan): `yargitay:328998900` (9941 kar.)

**A başı:** MAHKEMESİ :Asliye Hukuk Mahkemesi (Tüketici mahkemesi Sıfatıyla) Taraflar arasındaki “tazminat” davasından dolayı yapılan yargılama sonunda; Mengen Asliye Hukuk (Tüketici Mahkemesi Sıfatıyla) Mahkemesince davanın reddine dair verilen 13.02.2014 gün v

**B başı:** MAHKEMESİ :Asliye Hukuk Mahkemesi ( Tüketici Mahkemesi Sıfatıyla ) Taraflar arasındaki “tazminat” davasından dolayı yapılan yargılama sonunda; Mengen Asliye Hukuk (Tüketici Mahkemesi Sıfatıyla) Mahkemesince davanın reddine dair verilen 13.02.2014 gün

**Farklı kısımlar:**

- (replace) ...MAHKEMESİ :Asliye Hukuk Mahkemesi **[A: (Tüketici mahkemesi Sıfatıyla)]** **[B: ( Tüketici Mahkemesi Sıfatıyla )]**
- (replace) ...reddine dair verilen 13.02.2014 gün ve **[A: E:2013/127, K:2014/37]** **[B: E:2013/143, K:2014/53]**
- (replace) ...13. Hukuk Dairesinin 30.6.2014 gün ve **[A: E:2014/23447, K:2014/21955]** **[B: E:2014/23564, K:2014/21977]**

---

## Çift 17: Jaccard 0.976

- A (elenen): `yargitay:97922500` (3374 kar.)
- B (tutulan): `yargitay:97915200` (3374 kar.)

**A başı:** Mahkemesi : Erzurum 2. Asliye Hukuk Mahkemesi Tarihi : 14/06/2012 (2.8.2012 Ek Karar) Numarası : 2012/195-2012/353 Taraflar arasında görülen dava sonucunda verilen hükmün, Yargıtayca incelenmesi davacı tarafından istenilmekle, temyiz isteğinin süresi

**B başı:** Mahkemesi : Erzurum 2. Asliye Hukuk Mahkemesi Tarihi : 14/06/2012 (2.8.2012 Ek Karar) Numarası : 2012/191-2012/349 Taraflar arasında görülen dava sonucunda verilen hükmün, Yargıtayca incelenmesi davacı tarafından istenilmekle, temyiz isteğinin süresi

**Farklı kısımlar:**

- (replace) ...14/06/2012 (2.8.2012 Ek Karar) Numarası : **[A: 2012/195-2012/353]** **[B: 2012/191-2012/349]**

---

## Çift 18: Jaccard 0.900

- A (elenen): `yargitay:328998200` (9918 kar.)
- B (tutulan): `yargitay:328998900` (9941 kar.)

**A başı:** MAHKEMESİ :Asliye Hukuk Mahkemesi (Tüketici Mahkemesi Sıfatıyla) Taraflar arasındaki “tazminat” davasından dolayı yapılan yargılama sonunda; Mengen Asliye Hukuk (Tüketici Mahkemesi Sıfatıyla) Mahkemesince davanın reddine dair verilen 13.02.2014 gün v

**B başı:** MAHKEMESİ :Asliye Hukuk Mahkemesi ( Tüketici Mahkemesi Sıfatıyla ) Taraflar arasındaki “tazminat” davasından dolayı yapılan yargılama sonunda; Mengen Asliye Hukuk (Tüketici Mahkemesi Sıfatıyla) Mahkemesince davanın reddine dair verilen 13.02.2014 gün

**Farklı kısımlar:**

- (replace) ...MAHKEMESİ :Asliye Hukuk Mahkemesi **[A: (Tüketici]** **[B: ( Tüketici]**
- (replace) ...MAHKEMESİ :Asliye Hukuk Mahkemesi (Tüketici Mahkemesi **[A: Sıfatıyla)]** **[B: Sıfatıyla )]**
- (replace) ...reddine dair verilen 13.02.2014 gün ve **[A: E:2013/122 K:2014/32]** **[B: E:2013/143, K:2014/53]**

---

## Çift 19: Jaccard 0.845

- A (elenen): `yargitay:103308700` (7295 kar.)
- B (tutulan): `yargitay:103310000` (7345 kar.)

**A başı:** MAHKEMESİ : İstanbul 6. Tüketici Mahkemesi TARİHİ : 26/11/2013 NUMARASI : 2011/482-2013/1690 Taraflar arasındaki alacak davasının yapılan yargılaması sonunda ilamda yazılı nedenlerden dolayı davanın kısmen kabulüne kısmen reddine yönelik olarak veril

**B başı:** MAHKEMESİ : İstanbul 6. Tüketici Mahkemesi TARİHİ : 25/06/2013 NUMARASI : 2011/472-2013/805 Taraflar arasındaki alacak davasının yapılan yargılaması sonunda ilamda yazılı nedenlerden dolayı davanın kısmen kabulüne kısmen reddine yönelik olarak verile

**Farklı kısımlar:**

- (replace) ...İstanbul 6. Tüketici Mahkemesi TARİHİ : **[A: 26/11/2013]** **[B: 25/06/2013]**
- (replace) ...Mahkemesi TARİHİ : 26/11/2013 NUMARASI : **[A: 2011/482-2013/1690]** **[B: 2011/472-2013/805]**
- (replace) ...KARAR Davacı, davalıdan Ümraniye Çakmak mahallesi **[A: .. ada]** **[B: ..ada]**

---

## Çift 20: Jaccard 0.909

- A (elenen): `yargitay:102916900` (11205 kar.)
- B (tutulan): `yargitay:102915700` (11225 kar.)

**A başı:** MAHKEMESİ : İstanbul 4. Tüketici Mahkemesi TARİHİ : 16/10/2012 NUMARASI : 2010/1055-2012/930 Taraflar arasındaki ayıplı mal davasının yapılan yargılaması sonunda ilamda yazılı nedenlerden dolayı davanın kabulüne yönelik olarak verilen hükmün davalıla

**B başı:** MAHKEMESİ : İstanbul 4. Tüketici Mahkemesi TARİHİ : 16/10/2012 NUMARASI : 2010/1056-2012/931 . Taraflar arasındaki ayıplı mal davasının yapılan yargılaması sonunda ilamda yazılı nedenlerden dolayı davanın kabulüne yönelik olarak verilen hükmün davalı

**Farklı kısımlar:**

- (replace) ...Mahkemesi TARİHİ : 16/10/2012 NUMARASI : **[A: 2010/1055-2012/930]** **[B: 2010/1056-2012/931 .]**
- (replace) ...davalılar E. Konut Gayrimenkul Yatırım Ort. **[A: Şti vekili]** **[B: Şti. Vekili]**
- (replace) ...Avukat M.E. ve davacılar vekili Avukat **[A: S.G.'in]** **[B: S. G.'in]**

---

## Çift 21: Jaccard 0.882

- A (elenen): `yargitay:753776800` (9880 kar.)
- B (tutulan): `yargitay:753495800` (9962 kar.)

**A başı:** MAHKEMESİ :Tüketici Mahkemesi Taraflar arasındaki tazminat davasının yapılan yargılaması sonunda ilamda yazılı nedenlerden dolayı davanın reddine yönelik olarak verilen hükmün süresi içinde davacı avukatınca temyiz edilmesi üzerine dosya incelendi ge

**B başı:** MAHKEMESİ :Tüketici Mahkemesi Taraflar arasındaki tazminat davasının yapılan yargılaması sonunda ilamda yazılı nedenlerden dolayı davanın reddine yönelik olarak verilen hükmün süresi içinde davacı avukatınca temyiz edilmesi üzerine dosya incelendi ge

**Farklı kısımlar:**

- (replace) ...üzerine dosya incelendi gereği konuşulup düşünüldü. **[A: KARAR]** **[B: K A R A R]**
- (insert) ...konuşulup düşünüldü. KARAR Davacı, “ ... **[A: ]** **[B: Olympiakent]**
- (replace) ...“ adıyla bilinen projede yer alan **[A: 6.Bölge, E-5]** **[B: 5.Bölge, H-6]**

---

## Çift 22: Jaccard 0.838

- A (elenen): `yargitay:142544100` (4691 kar.)
- B (tutulan): `yargitay:140975300` (4699 kar.)

**A başı:** MAHKEMESİ : PINARHİSAR ASLİYE HUKUK MAHKEMESİ TARİHİ : 13/11/2013 NUMARASI : 2013/218-2013/211 Taraflar arasındaki tüketici hakem heyeti kararının iptali davasının mahkemece yapılan yargılaması sonucunda, davanın kabulüne yönelik olarak verilen hükmü

**B başı:** MAHKEMESİ : PINARHİSAR ASLİYE HUKUK(TÜKETİCİ) MAHKEMESİ TARİHİ : 13/12/2013 NUMARASI : 2013/67-2013/244 Taraflar arasındaki Tüketici Hakem Heyeti Kararının İptali davasının mahkemece yapılan yargılaması sonucunda, davanın kabulüne yönelik olarak veri

**Farklı kısımlar:**

- (replace) ...MAHKEMESİ : PINARHİSAR ASLİYE **[A: HUKUK]** **[B: HUKUK(TÜKETİCİ)]**
- (replace) ...PINARHİSAR ASLİYE HUKUK MAHKEMESİ TARİHİ : **[A: 13/11/2013]** **[B: 13/12/2013]**
- (replace) ...MAHKEMESİ TARİHİ : 13/11/2013 NUMARASI : **[A: 2013/218-2013/211]** **[B: 2013/67-2013/244]**

---

## Çift 23: Jaccard 0.837

- A (elenen): `yargitay:224999800` (7761 kar.)
- B (tutulan): `yargitay:239930000` (7850 kar.)

**A başı:** MAHKEMESİ :Tüketici Mahkemesi Taraflar arasındaki alacak davasının yapılan yargılaması sonunda ilamda yazılı nedenlerden dolayı davanın kısmen kabulüne kısmen reddine yönelik olarak verilen hükmün süresi içinde taraflar avukatınca temyiz edilmesi üze

**B başı:** MAHKEMESİ :Tüketici Mahkemesi Taraflar arasındaki alacak davasının yapılan yargılaması sonunda ilamda yazılı nedenlerden dolayı davanın kısmen kabulüne kısmen reddine yönelik olarak verilen hükmün süresi içinde taraflar avukatınca temyiz edilmesi üze

**Farklı kısımlar:**

- (replace) ...KARAR Davacı, dava dışı arsa sahibi **[A: Mehmet Rıfat Aras]** **[B: ...]**
- (replace) ...yapılan kat karşılığı inşaat sözleşmesi gereğince **[A: Güzeloba]** **[B: ...]**
- (replace) ...havuzu, spor kompleksinden oluşan site inşaatından **[A: B]** **[B: A]**

---

## Çift 24: Jaccard 0.847

- A (elenen): `yargitay:291532600` (14226 kar.)
- B (tutulan): `yargitay:292275600` (14329 kar.)

**A başı:** MAHKEMESİ :ASLİYE ... (TÜKETİCİ) MAHKEMESİ Taraflar arasında görülen ... Heyeti Kararının iptali davasının yapılan muhakemesi sonucunda verilen hüküm davacı vekili tarafından temyiz edilmiştir. Mahkemece verilen ek karar ile esas kararın kesin olarak

**B başı:** MAHKEMESİ :ASLİYE ...(TÜKETİCİ) MAHKEMESİ Taraflar arasında görülen ... Heyeti Kararının iptali davasının yapılan muhakemesi sonucunda verilen hüküm davacı vekili tarafından temyiz edilmiştir. Mahkemece verilen ek karar ile esas kararın kesin olarak 

**Farklı kısımlar:**

- (replace) ...MAHKEMESİ :ASLİYE **[A: ... (TÜKETİCİ)]** **[B: ...(TÜKETİCİ)]**
- (insert) ...hükümle birlikte red kararını temyiz etmiştir. **[A: ]** **[B: Temyiz isteminin süresi içinde olduğu anlaşıldıktan sonra dosyadaki bütün kağıtlar okunup gereği düşünüldü:]**
- (replace) ...Tüketici Sorunları İl Hakem Heyeti Başkanlığı **[A: tarafından]** **[B: tarafından,]**

---

## Çift 25: Jaccard 0.854

- A (elenen): `yargitay:294046600` (10316 kar.)
- B (tutulan): `yargitay:294247200` (10422 kar.)

**A başı:** MAHKEMESİ :ASLİYE HUKUK (TÜKETİCİ) MAHKEMESİ Taraflar arasında görülen, Tüketici Sorunları Hakem Heyeti kararına itiraz davasının yapılan yargılaması sonunda, mahalli mahkemece verilen hüküm davacı tarafından süresinde temyiz edilmiştir. Temyiz istem

**B başı:** MAHKEMESİ :ASLİYE HUKUK (TÜKETİCİ) MAHKEMESİ Taraflar arasında görülen, Tüketici Sorunları Hakem Heyeti kararına itiraz davasının yapılan yargılaması sonunda, mahalli mahkemece verilen hüküm davacı vekili tarafından süresinde temyiz edilmiştir. Temyi

**Farklı kısımlar:**

- (insert) ...sonunda, mahalli mahkemece verilen hüküm davacı **[A: ]** **[B: vekili]**
- (replace) ...bütün kağıtlar okunup gereği düşünüldü: Davacı **[A: vekili; ... Tüketici Sorunları]** **[B: vekili dilekçesinde;]**
- (replace) ...Tüketici Sorunları Hakem Heyeti tarafından verilen, **[A: kayıp-kaçak bedeli,]** **[B: kayıp-kaçak, dağıtım,]**

---

## Çift 26: Jaccard 0.858

- A (elenen): `yargitay:273738300` (7841 kar.)
- B (tutulan): `yargitay:239930000` (7850 kar.)

**A başı:** MAHKEMESİ :Tüketici Mahkemesi Taraflar arasındaki tazminat davasının yapılan yargılaması sonunda ilamda yazılı nedenlerden dolayı davanın kısmen kabulüne kısmen reddine yönelik olarak verilen hükmün süresi içinde taraflar avukatınca temyiz edilmesi ü

**B başı:** MAHKEMESİ :Tüketici Mahkemesi Taraflar arasındaki alacak davasının yapılan yargılaması sonunda ilamda yazılı nedenlerden dolayı davanın kısmen kabulüne kısmen reddine yönelik olarak verilen hükmün süresi içinde taraflar avukatınca temyiz edilmesi üze

**Farklı kısımlar:**

- (replace) ...MAHKEMESİ :Tüketici Mahkemesi Taraflar arasındaki **[A: tazminat]** **[B: alacak]**
- (replace) ...yapılan kat karşılığı inşaat sözleşmesi gereğince **[A: ......]** **[B: ...]**
- (replace) ...karşılığı inşaat sözleşmesi gereğince ...... mahallesi, **[A: ...]** **[B: 5478]**

---

## Çift 27: Jaccard 0.891

- A (elenen): `yargitay:769623500` (4246 kar.)
- B (tutulan): `yargitay:769642000` (4320 kar.)

**A başı:** MAHKEMESİ :Asliye Hukuk Mahkemesi (Tüketici Mahkemesi sıfatıyla) Taraflar arasındaki itiraz davasının yapılan yargılaması sonunda ilamda yazılı nedenlerden dolayı davanın reddine yönelik olarak verilen hükmün süresi içinde davacı avukatınca temyiz ed

**B başı:** MAHKEMESİ :Asliye Hukuk Mahkemesi (Tüketici Mahkemesi Sıfatıyla) Taraflar arasındaki itirazın iptali davasının yapılan yargılaması sonunda ilamda yazılı nedenlerden dolayı davanın reddine yönelik olarak verilen hükmün süresi içinde davacı avukatınca 

**Farklı kısımlar:**

- (replace) ...MAHKEMESİ :Asliye Hukuk Mahkemesi (Tüketici Mahkemesi **[A: sıfatıyla)]** **[B: Sıfatıyla)]**
- (replace) ...Mahkemesi (Tüketici Mahkemesi sıfatıyla) Taraflar arasındaki **[A: itiraz]** **[B: itirazın iptali]**
- (replace) ...olarak 200.00 TL olup 4077 sayılı **[A: Tüketici]** **[B: Tüketicinin]**

---

## Çift 28: Jaccard 0.910

- A (elenen): `yargitay:328995500` (9920 kar.)
- B (tutulan): `yargitay:328998900` (9941 kar.)

**A başı:** MAHKEMESİ :Asliye Hukuk Mahkemesi (Tüketici Mahkemesi Sıfatıyla) Taraflar arasındaki “tazminat” davasından dolayı yapılan yargılama sonunda; Mengen Asliye Hukuk (Tüketici Mahkemesi Sıfatıyla) Mahkemesince davanın reddine dair verilen 13.02.2014 gün v

**B başı:** MAHKEMESİ :Asliye Hukuk Mahkemesi ( Tüketici Mahkemesi Sıfatıyla ) Taraflar arasındaki “tazminat” davasından dolayı yapılan yargılama sonunda; Mengen Asliye Hukuk (Tüketici Mahkemesi Sıfatıyla) Mahkemesince davanın reddine dair verilen 13.02.2014 gün

**Farklı kısımlar:**

- (replace) ...MAHKEMESİ :Asliye Hukuk Mahkemesi **[A: (Tüketici]** **[B: ( Tüketici]**
- (replace) ...MAHKEMESİ :Asliye Hukuk Mahkemesi (Tüketici Mahkemesi **[A: Sıfatıyla)]** **[B: Sıfatıyla )]**
- (replace) ...reddine dair verilen 13.02.2014 gün ve **[A: E:2013/130 K:2014/40]** **[B: E:2013/143, K:2014/53]**

---

## Çift 29: Jaccard 0.976

- A (elenen): `yargitay:97923000` (3374 kar.)
- B (tutulan): `yargitay:97915200` (3374 kar.)

**A başı:** Mahkemesi : Erzurum 2. Asliye Hukuk Mahkemesi Tarihi : 14/06/2012 (2.8.2012 Ek Karar) Numarası : 2012/194-2012/352 Taraflar arasında görülen dava sonucunda verilen hükmün, Yargıtayca incelenmesi davacı tarafından istenilmekle, temyiz isteğinin süresi

**B başı:** Mahkemesi : Erzurum 2. Asliye Hukuk Mahkemesi Tarihi : 14/06/2012 (2.8.2012 Ek Karar) Numarası : 2012/191-2012/349 Taraflar arasında görülen dava sonucunda verilen hükmün, Yargıtayca incelenmesi davacı tarafından istenilmekle, temyiz isteğinin süresi

**Farklı kısımlar:**

- (replace) ...14/06/2012 (2.8.2012 Ek Karar) Numarası : **[A: 2012/194-2012/352]** **[B: 2012/191-2012/349]**

---

## Çift 30: Jaccard 0.902

- A (elenen): `yargitay:328996000` (9918 kar.)
- B (tutulan): `yargitay:328998900` (9941 kar.)

**A başı:** MAHKEMESİ :Asliye Hukuk Mahkemesi (Tüketici Mahkemesi Sıfatıyla) Taraflar arasındaki “tazminat” davasından dolayı yapılan yargılama sonunda; Mengen Asliye Hukuk (Tüketici Mahkemesi Sıfatıyla) Mahkemesince davanın reddine dair verilen 13.02.2014 gün v

**B başı:** MAHKEMESİ :Asliye Hukuk Mahkemesi ( Tüketici Mahkemesi Sıfatıyla ) Taraflar arasındaki “tazminat” davasından dolayı yapılan yargılama sonunda; Mengen Asliye Hukuk (Tüketici Mahkemesi Sıfatıyla) Mahkemesince davanın reddine dair verilen 13.02.2014 gün

**Farklı kısımlar:**

- (replace) ...MAHKEMESİ :Asliye Hukuk Mahkemesi **[A: (Tüketici]** **[B: ( Tüketici]**
- (replace) ...MAHKEMESİ :Asliye Hukuk Mahkemesi (Tüketici Mahkemesi **[A: Sıfatıyla)]** **[B: Sıfatıyla )]**
- (replace) ...reddine dair verilen 13.02.2014 gün ve **[A: E:2013/153 K:2014/63]** **[B: E:2013/143, K:2014/53]**

---

