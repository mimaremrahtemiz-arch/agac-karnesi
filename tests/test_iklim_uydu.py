"""İklim özeti, sera değerlendirmesi ve uydu indeksleri (ağsız)."""
import os
import tempfile
import unittest
from unittest import mock

from app.danisman import danis
from app.dogrulama import iklim, uydu
from app.karne import hesapla


def gunluk_yanit():
    tarihler, d = [], {k: [] for k in iklim.GUNLUK}
    for yil in (2024, 2025):
        for ay in range(1, 13):
            for gun in (1, 15):
                tarihler.append(f"{yil}-{ay:02d}-{gun:02d}")
                kis = ay in (11, 12, 1)
                d["precipitation_sum"].append(20.0)
                d["et0_fao_evapotranspiration"].append(50.0)
                d["temperature_2m_min"].append(-2.0 if ay == 1 else 8.0)
                d["temperature_2m_max"].append(15.0)
                d["temperature_2m_mean"].append(6.0 if ay == 1 else 16.0)
                d["sunshine_duration"].append(5 * 3600.0)
                d["shortwave_radiation_sum"].append(7.0 if kis else 20.0)
                d["wind_gusts_10m_max"].append(25.0 if (yil, ay) == (2025, 3) else 10.0)
    d["time"] = tarihler
    return {"daily": d}


class Iklim(unittest.TestCase):
    def test_ozet(self):
        o = iklim.ozetle(gunluk_yanit())
        self.assertEqual(o["yillik_yagis_mm"], 480)
        self.assertEqual(o["don_gunu_yilda"], 2.0)
        self.assertEqual(o["en_soguk_ay"], "Ocak")
        self.assertEqual(o["kis_gunluk_isinim_mj"], 7.0)
        self.assertEqual(o["kis_gunes_saati"], 30)  # 6 gün x 5 saat, yılda
        self.assertEqual(o["en_yuksek_hamle_ms"], 25.0)

    def test_sera_olcutleri(self):
        k = {x["ad"]: x for x in iklim.sera_degerlendir(iklim.ozetle(gunluk_yanit()), 5)}
        self.assertEqual(k["Kışın günlük güneş ışınımı (Kasım-Ocak)"]["durum"], "zayif")
        self.assertEqual(k["Kasım-Ocak güneşlenme süresi"]["durum"], "zayif")
        self.assertEqual(k["En soğuk ayın ortalaması (Ocak)"]["durum"], "zayif")
        self.assertEqual(k["Yıllık yağış"]["durum"], "bilgi")

    def test_adres(self):
        a = iklim.istek_adresi(39.837, 26.074)
        self.assertIn("latitude=39.8", a)
        self.assertIn("shortwave_radiation_sum", a)


class Uydu(unittest.TestCase):
    def test_indeksler(self):
        self.assertEqual(uydu.ndvi(0.1, 0.5), 0.667)
        self.assertEqual(uydu.ndwi(0.3, 0.1), 0.5)
        self.assertIsNone(uydu.ndvi(0, 0))

    def test_aylik_ozet(self):
        o = uydu.aylik_ozet([{"tarih": "2025-05-03", "ndvi": 0.6, "ndwi": -0.4},
                             {"tarih": "2025-05-20", "ndvi": 0.5, "ndwi": -0.3},
                             {"tarih": "2025-02-10", "ndvi": 0.05, "ndwi": 0.35}])
        self.assertEqual([x["ay"] for x in o["seri"]], ["2025-02", "2025-05"])
        self.assertEqual(o["su_gorulen_aylar"], ["2025-02"])
        self.assertIn("Copernicus", o["atif"])
        self.assertFalse(uydu.aylik_ozet([])["var"])

    def test_ofset(self):
        self.assertEqual(uydu._ofset({"s2:processing_baseline": "05.09"}), 1000)
        self.assertEqual(uydu._ofset({"s2:processing_baseline": "02.14"}), 0)
        self.assertEqual(uydu._ofset({"s2:processing_baseline": "05.09", "earthsearch:boa_offset_applied": True}), 0)


class SeraDanisman(unittest.TestCase):
    def test_sera_notu_fao_olcutlerini_kullanir(self):
        okuma = {"agac_gorunuyor": True, "agac_grubu": "igne_yaprakli", "budanmis_ya_da_sekillendirilmis": False,
                 "gp_sinifi": 5, "gp_gerekce": "d", "egilme_yonu_goruntude": "sag", "gorsel_guven": "orta", "uyarilar": []}
        k = hesapla(okuma, kamera_yonu=0, enlem=39.8, boylam=26.1)
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {
                "AGAC_GECMIS": "acik", "AGAC_UYDU": "acik", "AGAC_SAGLAYICI": "mock",
                "AGAC_HARITA_DOSYA": os.path.join(d, "h.jsonl")}), \
             mock.patch.object(iklim, "cek", return_value=iklim.ozetle(gunluk_yanit())), \
             mock.patch.object(uydu, "cek", return_value=uydu.aylik_ozet([{"tarih": "2025-03-01", "ndvi": 0.1, "ndwi": 0.4}])), \
             mock.patch("app.dogrulama.ruzgar_gecmisi.cek", side_effect=OSError("yok")):
            sonuc = danis(k, 39.8, 26.1, "sera")
        n = sonuc["not"]
        self.assertIn("zayıf", n["ozet"])
        self.assertIn("rüzgâr yüküne", n["oneri"])
        self.assertTrue(any("su basması" in x for x in n["belirsizlikler"]))
        self.assertIn("sera_kriterleri", sonuc["veriler"]["iklim"])
        self.assertIn("seri", sonuc["veriler"]["uydu"])
        self.assertIn("iklim_ozeti", [x["arac"] for x in sonuc["iz"]])


if __name__ == "__main__":
    unittest.main()
