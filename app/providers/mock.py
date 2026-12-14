"""Anahtarsız çalışan sahte sağlayıcı.

Aynı fotoğraf her zaman aynı sonucu verir (görüntünün özetinden üretilir), ama sonuçlar
ağaca BAKMAZ. Yalnız arayüzü, akışı ve değerlendirme betiğini denemek içindir;
uyuşma oranı gibi sayılar bu sağlayıcıyla anlamsızdır.
"""
import hashlib

from app.providers.base import GorselSaglayici


class MockSaglayici(GorselSaglayici):
    ad = "mock"

    def oku(self, gorev, goruntu, medya_turu):
        h = hashlib.sha256(goruntu).digest()
        if gorev == "ruzgar":
            sinif = h[0] % 8
            yonler = ["sol", "sag", "kameradan_uzaga", "kameraya_dogru"]
            return {
                "agac_gorunuyor": True,
                "agac_grubu": ["igne_yaprakli", "genis_yaprakli"][h[1] % 2],
                "budanmis_ya_da_sekillendirilmis": h[2] % 7 == 0,
                "gp_sinifi": sinif,
                "gp_gerekce": "SAHTE SONUÇ: mock sağlayıcı fotoğrafa bakmaz.",
                "egilme_yonu_goruntude": "yok" if sinif == 0 else yonler[h[3] % 4],
                "gorsel_guven": ["dusuk", "orta", "yuksek"][h[4] % 3],
                "uyarilar": ["Mock sağlayıcı: sonuç gerçek değil."],
            }
        formlar = [f for f, b in zip(["kabuksu", "yaprakli", "calimsi"], h[5:8]) if b % 2]
        return {
            "kabuk_gorunuyor": True,
            "liken_var": bool(formlar),
            "kaplama_yuzde": "0" if not formlar else ["1-5", "5-25", "25-50", "50+"][h[8] % 4],
            "buyume_formlari": formlar,
            "tur_tahminleri": [],
            "gorsel_guven": ["dusuk", "orta", "yuksek"][h[9] % 3],
            "uyarilar": ["Mock sağlayıcı: sonuç gerçek değil."],
        }
