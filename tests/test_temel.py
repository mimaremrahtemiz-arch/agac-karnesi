"""Temel testler. Çalıştırma: python -m unittest discover -s tests -v  (proje klasöründen)."""
import io
import os
import unittest

os.environ.setdefault("AGAC_SAGLAYICI", "mock")

from app.karne import hesapla  # noqa: E402
from app.liken.hava import hava_sinifi  # noqa: E402
from app.ruzgar.griggs_putnam import guven_hesapla, hiz_araligi  # noqa: E402
from app.ruzgar.yon import aci_farki, ruzgar_yonu  # noqa: E402
from app.semalar import LIKEN_SEMASI, RUZGAR_SEMASI, LikenOkuma, RuzgarOkuma  # noqa: E402

ORNEK = {
    "agac_gorunuyor": True, "agac_grubu": "igne_yaprakli", "budanmis_ya_da_sekillendirilmis": False,
    "gp_sinifi": 3, "gp_gerekce": "test", "egilme_yonu_goruntude": "sag", "gorsel_guven": "yuksek", "uyarilar": [],
}


class Sema(unittest.TestCase):
    def test_alanlar_eslesiyor(self):
        self.assertEqual(set(RUZGAR_SEMASI["required"]), set(RuzgarOkuma.model_fields))
        self.assertEqual(set(LIKEN_SEMASI["required"]), set(LikenOkuma.model_fields))


class Olcek(unittest.TestCase):
    def test_sinif_3_araligi(self):
        a = hiz_araligi(3)
        self.assertEqual((a["alt_ms"], a["ust_ms"]), (4.9, 5.8))  # 11-13 mph

    def test_sinif_0_araliksiz(self):
        self.assertIsNone(hiz_araligi(0)["alt_ms"])

    def test_sinif_7_acik_uclu(self):
        a = hiz_araligi(7)
        self.assertIsNotNone(a["alt_ms"])
        self.assertIsNone(a["ust_ms"])

    def test_guven_dusurme(self):
        self.assertEqual(guven_hesapla("yuksek", "genis_yaprakli", False, True)[0], "orta")
        self.assertEqual(guven_hesapla("yuksek", "igne_yaprakli", True, True)[0], "dusuk")


class Yon(unittest.TestCase):
    def test_kuzeye_bakarken_saga_egik(self):
        # Kamera kuzeye bakıyor, tepe sağa (doğuya) uzanıyor -> rüzgâr batıdan.
        y = ruzgar_yonu("sag", 0)
        self.assertEqual(y["ruzgar_geldigi_derece"], 270.0)
        self.assertEqual(y["yerel_ad"], "Günbatısı")

    def test_kameradan_uzaga(self):
        # Kamera güneydoğuya (135) bakıyor, tepe kameradan uzağa -> rüzgâr kuzeybatıdan (315).
        self.assertEqual(ruzgar_yonu("kameradan_uzaga", 135)["ruzgar_geldigi_derece"], 315.0)

    def test_yon_yoksa(self):
        self.assertFalse(ruzgar_yonu("sag", None)["hesaplandi"])
        self.assertFalse(ruzgar_yonu("belirsiz", 90)["hesaplandi"])

    def test_aci_farki(self):
        self.assertEqual(aci_farki(350, 10), 20)


class Liken(unittest.TestCase):
    def test_siniflar(self):
        temel = {"kabuk_gorunuyor": True, "liken_var": True, "tur_tahminleri": [], "gorsel_guven": "orta", "uyarilar": []}
        self.assertEqual(hava_sinifi({**temel, "kaplama_yuzde": "25-50", "buyume_formlari": ["calimsi", "yaprakli"]})["sinif"], "A")
        self.assertEqual(hava_sinifi({**temel, "kaplama_yuzde": "5-25", "buyume_formlari": ["yaprakli"]})["sinif"], "B")
        self.assertEqual(hava_sinifi({**temel, "kaplama_yuzde": "1-5", "buyume_formlari": ["kabuksu"]})["sinif"], "C")
        self.assertEqual(hava_sinifi({**temel, "liken_var": False, "kaplama_yuzde": "0", "buyume_formlari": []})["sinif"], "D")


class Karne(unittest.TestCase):
    def test_hesapla_ve_konum_yuvarlama(self):
        k = hesapla(ORNEK, kamera_yonu=0, enlem=39.83721, boylam=26.07455)
        self.assertEqual(k["konum"]["enlem"], 39.8)
        self.assertEqual(k["ruzgar"]["yon"]["ruzgar_geldigi_derece"], 270.0)
        self.assertFalse(k["ruzgar"]["atlas"]["var"])


class Api(unittest.TestCase):
    def setUp(self):
        from fastapi.testclient import TestClient

        from app.main import app
        self.c = TestClient(app)

    def _png(self):
        return b"\x89PNG\r\n\x1a\n" + os.urandom(64)

    def test_saglik(self):
        self.assertEqual(self.c.get("/api/saglik").json()["saglayici"]["ad"], "mock")

    def test_karne_ve_onay(self):
        r = self.c.post("/api/karne", files={"agac_foto": ("a.png", io.BytesIO(self._png()), "image/png"),
                                             "kabuk_foto": ("k.png", io.BytesIO(self._png()), "image/png")},
                        data={"kamera_yonu": "90"})
        self.assertEqual(r.status_code, 200, r.text)
        k = r.json()
        self.assertIn("hiz", k["ruzgar"])
        self.assertIsNotNone(k["liken"])
        r2 = self.c.post("/api/hesapla", json={"ruzgar_okuma": {**k["ruzgar"]["okuma"], "gp_sinifi": 4}, "kamera_yonu": 90})
        self.assertEqual(r2.status_code, 200, r2.text)
        self.assertTrue(r2.json()["onaylandi"])
        self.assertEqual(r2.json()["ruzgar"]["hiz"]["sinif"], 4)

    def test_yanlis_bicim(self):
        r = self.c.post("/api/karne", files={"agac_foto": ("a.txt", io.BytesIO(b"merhaba"), "text/plain")})
        self.assertEqual(r.status_code, 415)


if __name__ == "__main__":
    unittest.main()
