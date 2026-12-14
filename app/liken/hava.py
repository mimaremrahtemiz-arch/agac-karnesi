"""İKİNCİ ADIM (deneysel): liken okumasından basit hava temizliği sınıfı.

Kurallar data/liken_siniflari.json içinde yazılı ve henüz kalibre edilmedi.
Atölyede önce rüzgâr okuması bitirilecek; bu modül ondan sonra test setiyle ayarlanacak.
"""
from app.veri import json_oku, kaynaklar

YUKSEK_KAPLAMA = {"5-25", "25-50", "50+"}


def hava_sinifi(okuma: dict) -> dict:
    tablo = json_oku("liken_siniflari.json")
    formlar = set(okuma.get("buyume_formlari") or [])
    kaplama = okuma.get("kaplama_yuzde", "0")
    uyarilar = []
    if not okuma.get("kabuk_gorunuyor", True):
        kod = "D"
        uyarilar.append("Fotoğrafta değerlendirilebilir kabuk görülmedi.")
    elif not okuma.get("liken_var") or kaplama == "0":
        kod = "D"
    elif "calimsi" in formlar and kaplama in YUKSEK_KAPLAMA:
        kod = "A"
    elif "yaprakli" in formlar:
        kod = "B"
    else:
        kod = "C"
    guven = okuma.get("gorsel_guven", "dusuk")
    if guven == "yuksek":
        guven = "orta"
        uyarilar.append("Liken sınıflaması kalibre edilmediği için güven en fazla 'orta' gösterilir.")
    s = tablo["siniflar"][kod]
    return {
        "deneysel": True,
        "sinif": kod,
        "ad": s["ad"],
        "aciklama": s["aciklama"],
        "guven": guven,
        "uyarilar": uyarilar,
        "kaynaklar": kaynaklar(tablo["kaynak_idler"]),
    }
