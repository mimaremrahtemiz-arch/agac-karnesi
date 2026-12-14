"""Ortak harita ve danışman ajanı testleri (ağsız, anahtarsız)."""
import os
import tempfile
import unittest
from types import SimpleNamespace as NS
from unittest import mock

from app import harita
from app.danisman import danis
from app.karne import hesapla


def okuma(sinif, egilme="sag"):
    return {"agac_gorunuyor": True, "agac_grubu": "igne_yaprakli", "budanmis_ya_da_sekillendirilmis": False,
            "gp_sinifi": sinif, "gp_gerekce": "deneme", "egilme_yonu_goruntude": egilme,
            "gorsel_guven": "orta", "uyarilar": []}


class GeciciHarita(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.p = mock.patch.dict(os.environ, {"AGAC_HARITA_DOSYA": os.path.join(self.d.name, "h.jsonl"),
                                              "AGAC_GECMIS": "kapali", "AGAC_SAGLAYICI": "mock"})
        self.p.start()

    def tearDown(self):
        self.p.stop()
        self.d.cleanup()


class Harita(GeciciHarita):
    def test_kayit_fotograf_ve_tam_konum_tutmaz(self):
        k = hesapla(okuma(4), kamera_yonu=0, enlem=39.83721, boylam=26.07455)
        kayit = harita.ekle(k)
        self.assertEqual((kayit["enlem"], kayit["boylam"]), (39.8, 26.1))
        self.assertEqual(set(kayit), {"enlem", "boylam", "sinif", "alt_ms", "ust_ms", "yon_derece", "guven",
                                      "onaylandi", "hava_sinifi", "tarih"})

    def test_ayni_hucre_birlesir(self):
        for e in (39.81, 39.82, 39.79):
            harita.ekle(hesapla(okuma(3), kamera_yonu=0, enlem=e, boylam=26.1))
        harita.ekle(hesapla(okuma(6), kamera_yonu=0, enlem=40.5, boylam=27.0))
        hs = harita.hucreler()
        self.assertEqual(len(hs), 2)
        self.assertEqual(hs[0]["agac_sayisi"], 3)
        self.assertEqual(len(harita.yakin_hucreler(39.8, 26.1, 25)), 1)

    def test_konumsuz_eklenmez(self):
        with self.assertRaises(ValueError):
            harita.ekle(hesapla(okuma(3), kamera_yonu=0))


class Danisman(GeciciHarita):
    def test_kurali_turbin_esik(self):
        k = hesapla(okuma(1), kamera_yonu=0, enlem=39.8, boylam=26.1)  # I: 3.1-4.0 m/s, eşiğe değiyor
        d = danis(k, 39.8, 26.1, "kucuk_turbin")
        self.assertIn("sınırda", d["not"]["ozet"])
        ust = danis(hesapla(okuma(5), kamera_yonu=0), None, None, "kucuk_turbin")  # V: 6.7-8.0 m/s
        self.assertIn("üstünde", ust["not"]["ozet"])
        self.assertEqual(d["not"]["kip"], "kurallı (model yok)")
        self.assertEqual([x["arac"] for x in d["iz"]], ["atlas_degeri", "gecmis_ruzgar", "yakin_agaclar", "amac_esikleri"])
        self.assertTrue(any("4,0-4,5" in g for g in d["not"]["gerekceler"]))

    def test_kurali_sera_yon_onerir(self):
        k = hesapla(okuma(5), kamera_yonu=0, enlem=39.8, boylam=26.1)
        d = danis(k, 39.8, 26.1, "sera")
        self.assertIn("batıdan", d["not"]["oneri"])

    def test_claude_dongusu_sahte_istemciyle(self):
        k = hesapla(okuma(4), kamera_yonu=0, enlem=39.8, boylam=26.1)
        not_ = {"ozet": "o", "oneri": "n", "gerekceler": ["g"], "belirsizlikler": [], "sonraki_adim": "s", "guven": "orta"}
        yanitlar = [
            NS(stop_reason="tool_use", content=[NS(type="tool_use", id="t1", name="amac_esikleri", input={}),
                                                 NS(type="tool_use", id="t2", name="yakin_agaclar", input={"km": 10})]),
            NS(stop_reason="tool_use", content=[NS(type="tool_use", id="t3", name="notu_yaz", input=not_)]),
        ]
        istemci = NS(messages=NS(create=mock.Mock(side_effect=yanitlar)))
        d = danis(k, 39.8, 26.1, "kucuk_turbin", istemci=istemci)
        self.assertEqual(d["not"]["kip"], "model")
        self.assertEqual([x["arac"] for x in d["iz"]], ["amac_esikleri", "yakin_agaclar", "notu_yaz"])
        ikinci = istemci.messages.create.call_args_list[1].kwargs["messages"][2]["content"]  # liste sonradan büyüyor
        self.assertEqual({b["tool_use_id"] for b in ikinci}, {"t1", "t2"})


class Api(GeciciHarita):
    def test_uclar(self):
        from fastapi.testclient import TestClient

        from app.main import app
        c = TestClient(app)
        k = hesapla(okuma(4), kamera_yonu=0, enlem=39.8, boylam=26.1)
        self.assertEqual(c.post("/api/harita", json={"karne": k}).status_code, 200)
        self.assertEqual(len(c.get("/api/harita").json()["hucreler"]), 1)
        r = c.post("/api/danisman", json={"karne": k, "amac": "kucuk_turbin", "enlem": 39.8, "boylam": 26.1})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["iz"][2]["veri_var"], True)  # haritadaki kendi hücresi
        self.assertEqual(c.post("/api/danisman", json={"karne": k, "amac": "x"}).status_code, 422)
        self.assertEqual(c.get("/harita").status_code, 200)


if __name__ == "__main__":
    unittest.main()
