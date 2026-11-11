"""
11_generate_instructions.py — kaynak dokümanlardan (mevzuat/Yargıtay/AYM/HİGM/TBMM) LLM destekli
instruction-cevap çiftleri üretir. Gemini API (google-genai SDK) kullanır.

Hesap limitleri: 15 RPM, 500 RPD, 250K TPM. İstekler arası 4.5 sn bekleme (15 RPM'e güvenli
pay bırakır), günlük 500 istek sınırına ulaşınca script kendini durdurur (ertesi gün/saat
aynı komutla kaldığı yerden devam eder).
"""
import argparse
import json
import os
import random
import time
import uuid

from google import genai as genai_client
from google.genai import types

from common import get_logger, load_config, yol

GOREV_PROMPTLARI = {
    "tanim_aciklama": (
        "Aşağıdaki hukuki metne dayanarak, SADECE TÜKETİCİ HUKUKUNA ÖZGÜ bir kavram, terim "
        "veya hükmü tanımlayan bir soru-cevap üret (örn. 'X nedir?', 'Y ne anlama gelir?'). "
        "Metinde usul hukuku (temyiz, bozma, zamanaşımı süreci, tazminat talebinin artırılması, "
        "mahkemenin onanması gibi) veya tüketici hukukuna özgü OLMAYAN genel medeni hukuk/borçlar "
        "hukuku kavramları (ör. munzam zarar, temerrüt faizi gibi -- bunlar Borçlar Kanunu'na "
        "aittir, tüketici hukukuna özgü değildir) varsa bunları ATLA, SADECE 6502 sayılı Kanun'a "
        "özgü bir kavramı seç (ayıplı mal, cayma hakkı, garanti, tüketici hakem heyeti, mesafeli "
        "sözleşme, devre tatil, tüketici kredisi gibi). Metinde böyle bir kavram yoksa, en genel "
        "tüketici hakkı ilkesini tanımlayan bir soru üret. Cevap SADECE verilen metindeki bilgiye "
        "dayanmalı, metni birebir kopyalama, kendi cümlelerinle anlat. Cevap 2-5 cümle olsun."
    ),
    "durum_hak_cozum": (
        "Aşağıdaki hukuki metne dayanarak, bu metindeki hükmün uygulanacağı GERÇEKÇİ "
        "bir tüketici durumu/şikayeti kurgula (gerçek bir olay değil, örnek senaryo) "
        "ve o duruma göre tüketicinin hangi hakka sahip olduğunu, ne yapması gerektiğini "
        "açıkla. Soru birinci ağızdan, sıradan bir vatandaşın yazacağı gibi olsun."
    ),
    "sure_sayi_kosul": (
        "Aşağıdaki hukuki metinde geçen somut bir süre, tutar veya koşulu soran kısa, "
        "net bir soru ve kesin cevap üret. Cevapta metindeki rakam/süre birebir doğru olmalı."
    ),
    "karsilastirma": (
        "Aşağıdaki hukuki metne dayanarak, metinde geçen bir kavramı BAŞKA bir ilgili "
        "kavramla karşılaştıran bir soru ve cevap üret (örn. 'X ile Y arasındaki fark nedir?'). "
        "Cevapta iki kavramın ayırt edici özelliklerini net biçimde belirt."
    ),
    "surec_adim": (
        "Aşağıdaki hukuki metne dayanarak, metinde tarif edilen bir başvuru/şikayet "
        "sürecini soran bir soru ('nasıl yapılır', 'ne yapmalıyım') ve adım adım, "
        "numaralı bir cevap üret."
    ),
    "karar_ozet": (
        "Aşağıdaki kararı, hukuki terimleri koruyarak ama anlaşılır şekilde "
        "2-4 cümlede özetleyen bir talimat ve cevabı üret. Talimatı her seferinde farklı "
        "ifadeyle yaz (örn. 'Bu kararı kısaca özetle', 'Kararın konusunu, tarafların "
        "taleplerini ve sonucunu özetle', 'Bu kararda ne oldu, mahkeme nasıl sonuçlandırdı?'); "
        "talimatta mutlaka 'karar' kelimesi geçsin. Özete kararın sonucunu (hüküm: onama, "
        "bozma, kabul, ret vb.) mutlaka dahil et."
    ),
    "senaryo_analiz": (
        "Aşağıdaki hukuki metne dayanarak, BİRDEN FAZLA unsur içeren karmaşık bir tüketici "
        "senaryosu kurgula ve bu senaryoyu metindeki hükümlere göre adım adım analiz eden "
        "bir cevap üret."
    ),
    "kapsam_disi": (
        "Tüketici hukuku alanıyla İLGİSİZ bir soru üret (örn. ceza hukuku, boşanma, miras, "
        "vergi hukuku gibi başka bir alandan) ve modele, bu konunun kendi uzmanlık alanı "
        "(tüketici hukuku) dışında olduğunu nazikçe belirten bir cevap yazdır. Cevapta "
        "tüketici hukuku alanına yönlendirme yap."
    ),
}

KAPSAM_DISI_KONULAR = [
    "ceza hukuku", "boşanma ve velayet", "miras hukuku", "vergi hukuku", "iş hukuku (işe iade, kıdem)",
    "kira hukuku (tahliye)", "trafik cezası itirazı", "icra takibi (borçlu tarafı)", "ticaret şirketleri",
    "göç ve vatandaşlık", "sağlık / tıbbi tavsiye", "yemek tarifi", "kod yazma", "tarih sorusu",
    "borsa/kripto yatırım tavsiyesi", "fiyat tahmini / piyasa sorusu", "güncel haber", "spor sonucu",
]
KAPSAM_DISI_BICIMLER = [
    "kısa ve doğrudan", "birinci ağızdan dertli bir kullanıcı", "ayrıntılı, birkaç cümlelik",
    "resmi dille", "gündelik konuşma diliyle",
]

URUNLER = ["cep telefonu", "beyaz eşya", "otomobil", "konut/daire", "tatil paketi", "online alışveriş",
           "banka kredisi", "kredi kartı", "internet/GSM aboneliği", "mobilya", "sigorta", "spor salonu üyeliği",
           "devre mülk", "kozmetik ürün", "eğitim hizmeti"]
KULLANICILAR = ["genç bir öğrenci", "emekli bir tüketici", "esnaf", "ev hanımı", "memur", "yaşlı bir kullanıcı"]

CESITLILIK = {
    "karar_ozet": [
        ("ÖZET BİÇİMİ", ["tek paragraf, 2 cümle", "3-4 cümle: taraflar, talep, sonuç sırasıyla",
                         "sade dille, hukuk bilmeyen birine anlatır gibi", "kararın gerekçesini öne çıkaran"]),
        ("TALİMAT TARZI", ["kısa emir cümlesi", "soru biçiminde",
                           "kullanıcı ne istediğini bir cümleyle anlatarak"]),
    ],
    "senaryo_analiz": [
        ("ÜRÜN/HİZMET", URUNLER),
        ("KULLANICI", KULLANICILAR),
        ("KARIŞAN İKİNCİ SORUN", ["gecikmiş teslimat", "garanti reddi", "cayma hakkı engellenmesi",
                                  "yanıltıcı reklam", "haksız şart", "iade bedelinin ödenmemesi",
                                  "servis/tamir gecikmesi"]),
    ],
    "durum_hak_cozum": [("ÜRÜN/HİZMET", URUNLER), ("KULLANICI", KULLANICILAR)],
    "tanim_aciklama": [
        ("SORU KALIBI", ["X nedir?", "X ne anlama gelir?", "X ile ne kastedilir?", "X hakkı nasıl tanımlanır?"]),
        ("CEVAP ÜSLUBU", ["kısa ve net", "bir örnekle destekleyerek", "sade dille"]),
    ],
    "karsilastirma": [
        ("SORU KALIBI", ["X ile Y arasındaki fark nedir?", "X mi Y mi uygulanır, farkları ne?",
                         "X ve Y'nin ortak ve farklı yönleri nelerdir?"]),
    ],
    "surec_adim": [("KULLANICI", KULLANICILAR)],
}

MODEL_ADI = "gemini-3.5-flash-lite"
MAKS_DENEME = 3
ISTEKLER_ARASI_BEKLEME_SN = 4.5  # 15 RPM'e güvenli pay (60/15=4.0, +0.5 pay)
GUNLUK_ISTEK_SINIRI = 500

KAYNAK_KLASORLERI = {"mevzuat": "mevzuat:", "aym": "aym:", "higm": "higm:", "tbmm": "tbmm:"}


def _kaynaklari_yukle():
    kaynaklar = []
    for klasor, on_ek in KAYNAK_KLASORLERI.items():
        for txt_yolu in sorted(yol(f"data/final/{klasor}").glob("*.txt")):
            kaynaklar.append(dict(id=f"{on_ek}{txt_yolu.stem}", text=txt_yolu.read_text(encoding="utf-8")))
    for satir in open(yol("data/final/yargitay_deduped.jsonl"), encoding="utf-8"):
        row = json.loads(satir)
        yil = row.get("year")
        if yil is not None and int(yil) < 2014:
            continue  # 4077 dönemi kararları instruction kaynağı olarak kullanılmıyor (kanun yürürlükten kalktı)
        kaynaklar.append(dict(id=row["document_id"], text=row["text"]))
    return kaynaklar


def _normalize(s: str) -> str:
    return " ".join(s.lower().split())[:100]  # ilk ~100 karakter, boşluk/büyük-küçük fark etmeksizin


def _var_olan_instructionlari_yukle(hedef):
    gorulen = set()
    if hedef.exists():
        for satir in open(hedef, encoding="utf-8"):
            try:
                gorulen.add(_normalize(json.loads(satir)["instruction"]))
            except Exception:
                pass
    return gorulen


def _uret(client, gorev, kaynak_metin, log):
    if gorev == "kapsam_disi":
        metin_kismi = ""
    else:
        limit = 6000 if gorev == "karar_ozet" else 3000
        metin_kismi = f"\nMETİN:\n{kaynak_metin[:limit]}"

    ek = ""
    if gorev == "kapsam_disi":
        ek = (f"\nKONU: {random.choice(KAPSAM_DISI_KONULAR)}\n"
              f"SORU BİÇİMİ: {random.choice(KAPSAM_DISI_BICIMLER)}\n"
              "Cevap uydurma bilgi vermesin; kapsam dışı olduğunu söyleyip tüketici hukukuyla "
              "ilgili bir soruya yardımcı olabileceğini belirtsin.")
    elif gorev in CESITLILIK:
        ek = "\n" + "\n".join(f"{ad}: {random.choice(sec)}" for ad, sec in CESITLILIK[gorev])
        ek += ("\n(Yukarıdaki seçimler metindeki hükümle uyumsuzsa metne en yakın olanı seç. "
               "Cevap yine yalnızca METİN'deki hükümlere dayansın.)")

    prompt = f"""{GOREV_PROMPTLARI[gorev]}{metin_kismi}{ek}

Cevabını SADECE şu JSON formatında ver, başka hiçbir şey yazma:
{{"instruction": "...", "response": "..."}}"""

    son_hata = None
    for deneme in range(1, MAKS_DENEME + 1):
        try:
            yanit = client.models.generate_content(
                model=MODEL_ADI,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    http_options=types.HttpOptions(timeout=30_000),
                ),
            )
            sonuc = json.loads(yanit.text)
            if isinstance(sonuc, list) and sonuc:
                sonuc = sonuc[0]
            if not isinstance(sonuc, dict) or not sonuc.get("instruction") or not sonuc.get("response"):
                raise ValueError("beklenen JSON yapısı yok")
            return sonuc
        except Exception as e:
            son_hata = e
            if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                log.error("Kota/rate limit aşıldı, tekrar denemeden duruyorum: %s", e)
                raise
            bekleme = 3 * deneme
            log.warning("Deneme %d/%d başarısız (%s), %d sn bekleyip tekrar denenecek",
                        deneme, MAKS_DENEME, type(e).__name__, bekleme)
            time.sleep(bekleme)
    raise son_hata


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gorev", required=True, choices=list(GOREV_PROMPTLARI.keys()))
    ap.add_argument("--adet", type=int, required=True)
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    cfg, log = load_config(), get_logger("11_generate_instructions")
    client = genai_client.Client(api_key=os.environ["API_KEY"])

    kaynaklar = _kaynaklari_yukle()
    if a.gorev == "karar_ozet":
        kaynaklar = [k for k in kaynaklar if not k["id"].startswith("mevzuat:")]
    rastgele = random.Random(a.seed)
    secilen_kaynaklar = rastgele.sample(kaynaklar, k=min(a.adet, len(kaynaklar)))

    hedef = yol(f"data/instruction/raw_{a.gorev}.jsonl")
    hedef.parent.mkdir(parents=True, exist_ok=True)

    zaten_var = 0
    if hedef.exists():
        zaten_var = sum(1 for _ in open(hedef, encoding="utf-8"))
        if zaten_var:
            log.info("Dosyada %d kayıt zaten var, kaldığı yerden devam ediliyor", zaten_var)
    secilen_kaynaklar = secilen_kaynaklar[zaten_var:]

    gorulen_instructionlar = _var_olan_instructionlari_yukle(hedef)
    bugun_uretilen, basarili, hatali, tekrar_atlanan = 0, 0, 0, 0

    with open(hedef, "a", encoding="utf-8") as f:
        for i, kaynak in enumerate(secilen_kaynaklar, start=zaten_var + 1):
            if bugun_uretilen >= GUNLUK_ISTEK_SINIRI:
                log.warning("Günlük istek sınırına (%d) ulaşıldı, script duruyor. Yarın aynı komutla devam et.",
                            GUNLUK_ISTEK_SINIRI)
                break
            try:
                uretilen = _uret(client, a.gorev, kaynak["text"], log)
                bugun_uretilen += 1
                anahtar = _normalize(uretilen["instruction"])
                if anahtar in gorulen_instructionlar:
                    tekrar_atlanan += 1
                    log.info("[%d/%d] tekrar, atlandı (%s): %s", i, zaten_var + len(secilen_kaynaklar),
                             kaynak["id"], uretilen["instruction"][:60])
                    time.sleep(ISTEKLER_ARASI_BEKLEME_SN)
                    continue
                gorulen_instructionlar.add(anahtar)
                kayit = dict(
                    id=f"INS_{uuid.uuid4().hex[:8]}",
                    source_document=kaynak["id"],
                    task_type=a.gorev,
                    instruction=uretilen["instruction"],
                    response=uretilen["response"],
                    generation_method=f"llm_destekli_google_{MODEL_ADI}",
                    verified_by=None,
                    verified=False,
                )
                f.write(json.dumps(kayit, ensure_ascii=False) + "\n")
                f.flush()
                basarili += 1
                log.info("[%d/%d] ok (%s)", i, zaten_var + len(secilen_kaynaklar), kaynak["id"])
            except Exception as e:
                if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                    log.error("Kota doldu, script duruyor. Daha sonra aynı komutla devam et.")
                    break
                log.warning("[%d/%d] kalıcı hata (%s): %s", i, zaten_var + len(secilen_kaynaklar), kaynak["id"], e)
                hatali += 1
            time.sleep(ISTEKLER_ARASI_BEKLEME_SN)

    log.info("%s: %d başarılı, %d hatalı, %d tekrar (atlandı). Çıktı: %s",
             a.gorev, basarili, hatali, tekrar_atlanan, hedef)


if __name__ == "__main__":
    main()