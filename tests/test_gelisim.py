"""Birleşik yer karnesi ve geçmiş rüzgâr karşılaştırması (ağsız) testleri."""
import os
import unittest
from unittest import mock

from app.birlesik import birlestir
from app.dogrulama import ruzgar_gecmisi
from app.karne import gecmis_ekle, hesapla


def okuma(sinif, egilme="sag", guven="yuksek", grup="igne_yaprakli"):
    return {"agac_gorunuyor": True, "agac_grubu": grup, "budanmis_ya_da_sekillendirilmis": False,
            "gp_sinifi": sinif, "gp_gerekce": "deneme", "egilme_yonu_goruntude": egilme,
            "gorsel_guven": guven, "uyarilar": []}


class Birlesik(unittest.TestCase):
    def test_tutarli_uc_agac_guveni_artirir(self):
        # Kamera kuzeye bakıyor, tepe sağa (doğuya) uzanıyor -> rüzgâr batıdan (270°).
        ks = [hesapla(okuma(s, guven="orta"), kamera_yonu=k) for s, k in [(3, 0), (4, 10), (3, 350)]]
        b = birlestir(ks)
        self.assertTrue(b["hiz"]["kesisim"])
        self.assertTrue(b["yon"]["tutarli"])
        self.assertAlmostEqual(b["yon"]["ruzgar_geldigi_derece"], 270, delta=5)
        self.assertEqual(b["guven"], "yuksek")

    def test_ortusmeyen_aralik_ve_dagnik_yon_guveni_dusurur(self):
        ks = [hesapla(okuma(1), kamera_yonu=0), hesapla(okuma(6), kamera_yonu=180)]
        b = birlestir(ks)
        self.assertFalse(b["hiz"]["kesisim"])
        self.assertFalse(b["yon"]["tutarli"])
        self.assertEqual(b["guven"], "dusuk")

    def test_aykiri_agac_isaretlenir(self):
        ks = [hesapla(okuma(3), kamera_yonu=0) for _ in range(3)] + [hesapla(okuma(3), kamera_yonu=180)]
        b = birlestir(ks)
        self.assertEqual(b["yon"]["aykiri_agaclar"], [3])

    def test_sinif_sifir_hiz_disinda_kalir(self):
        b = birlestir([hesapla(okuma(0, egilme="yok"))])
        self.assertFalse(b["hiz"]["hesaplandi"])
        self.assertFalse(b["yon"]["hesaplandi"])


class Gecmis(unittest.TestCase):
    YANIT = {"hourly": {"wind_speed_10m": [6.0, 6.0, 2.0, None], "wind_direction_10m": [270, 280, 90, 0]}}

    def test_ozet(self):
        o = ruzgar_gecmisi.ozetle(self.YANIT)
        self.assertEqual(o["saat_sayisi"], 3)
        self.assertEqual(o["ortalama_hiz_ms"], 4.7)
        self.assertEqual(o["hakim_yon"], "Batı")

    def test_karsilastirma(self):
        k = hesapla(okuma(4), kamera_yonu=0)  # IV: 5.8-7.2 m/s, batıdan
        c = ruzgar_gecmisi.karsilastir(ruzgar_gecmisi.ozetle(self.YANIT), k["ruzgar"]["hiz"], k["ruzgar"]["yon"])
        self.assertFalse(c["hiz_uyumlu"])
        self.assertTrue(c["yon_uyumlu"])

    def test_adres_konumu_yuvarlar(self):
        a = ruzgar_gecmisi.istek_adresi(39.83721, 26.07455, "2023-01-01", "2025-12-31")
        self.assertIn("latitude=39.8", a)
        self.assertIn("longitude=26.1", a)
        self.assertNotIn("39.837", a)

    def test_kapaliyken_ag_cagrisi_yok(self):
        with mock.patch.dict(os.environ, {"AGAC_GECMIS": "kapali"}), \
             mock.patch.object(ruzgar_gecmisi, "cek", side_effect=AssertionError("çağrılmamalı")):
            k = gecmis_ekle(hesapla(okuma(4), kamera_yonu=0), 39.8, 26.1)
        self.assertNotIn("gecmis", k["ruzgar"])

    def test_ag_hatasi_karneyi_bozmaz(self):
        with mock.patch.dict(os.environ, {"AGAC_GECMIS": "acik"}), \
             mock.patch.object(ruzgar_gecmisi, "cek", side_effect=OSError("ağ yok")):
            k = gecmis_ekle(hesapla(okuma(4), kamera_yonu=0), 39.8, 26.1)
        self.assertFalse(k["ruzgar"]["gecmis"]["var"])


class Api(unittest.TestCase):
    def test_birlestir_ucu(self):
        from fastapi.testclient import TestClient

        from app.main import app
        c = TestClient(app)
        ks = [hesapla(okuma(3), kamera_yonu=0) for _ in range(3)]
        r = c.post("/api/birlestir", json={"karneler": ks})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["agac_sayisi"], 3)
        self.assertEqual(c.post("/api/birlestir", json={"karneler": [{"x": 1}]}).status_code, 422)


if __name__ == "__main__":
    unittest.main()
