"""Griggs-Putnam sınıfından yıllık ortalama rüzgâr hızı aralığı ve güven düzeyi.

Model yalnız sınıfı okur; aralığı ve güveni bu kod, kaynaklı tablodan hesaplar.
"""
from app.veri import json_oku, kaynaklar

MPH_MS = 0.44704
GUVEN_SIRASI = ["dusuk", "orta", "yuksek"]


def _ms(deger):
    return None if deger is None else round(deger * MPH_MS, 1)


def hiz_araligi(sinif: int, tablo: str | None = None) -> dict:
    gp = json_oku("griggs_putnam.json")
    tablo = tablo or gp["varsayilan_tablo"]
    t = gp["tablolar"][tablo]
    aralik = t["araliklar_mph"].get(str(sinif))
    sinif_bilgi = gp["siniflar"][str(sinif)]
    sonuc = {
        "sinif": sinif,
        "ad": sinif_bilgi["ad"],
        "aciklama": sinif_bilgi["aciklama"],
        "tablo": tablo,
        "alt_ms": None,
        "ust_ms": None,
        "metin": None,
        "kaynaklar": kaynaklar([t["kaynak_id"]]),
        "tablo_notu": t["not"],
    }
    if aralik is None:
        sonuc["metin"] = (
            "Belirgin rüzgâr izi yok; kaynak bu sınıf için hız aralığı vermiyor."
            if sinif == 0 else "Kaynak tabloda bu sınıf için hız aralığı yok."
        )
        return sonuc
    alt, ust = _ms(aralik[0]), _ms(aralik[1])
    sonuc["alt_ms"], sonuc["ust_ms"] = alt, ust
    sonuc["metin"] = f"yaklaşık {alt} m/s ve üzeri" if ust is None else f"yaklaşık {alt}-{ust} m/s"
    return sonuc


def guven_hesapla(gorsel_guven: str, agac_grubu: str, budanmis: bool, agac_gorunuyor: bool) -> tuple[str, list[str]]:
    """Modelin görsel güvenini ölçeğin geçerlilik koşullarına göre düşürür."""
    if not agac_gorunuyor:
        return "dusuk", ["Fotoğrafta değerlendirilebilir ağaç görülmedi."]
    seviye = GUVEN_SIRASI.index(gorsel_guven)
    nedenler = []
    if agac_grubu != "igne_yaprakli":
        seviye -= 1
        nedenler.append("Ölçek en çok iğne yapraklı ağaçlarda kalibre edilmiştir.")
    if budanmis:
        seviye = 0
        nedenler.append("Budama ya da rüzgâr dışı şekil bozulması sonucu yanıltabilir.")
    return GUVEN_SIRASI[max(seviye, 0)], nedenler
