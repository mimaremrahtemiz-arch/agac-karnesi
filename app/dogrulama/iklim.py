"""Konumun iklim özeti ve sera için yer değerlendirmesi (Open-Meteo Historical Weather API, ERA5).

DURUM: Canlı servise karşı DENENMEDİ (bu ortamın ağı open-meteo.com'a izin vermiyor).
Yanıt ayrıştırma ve değerlendirme birim testleriyle sınandı. AGAC_GECMIS=acik ile açılır.

Eşikler yalnız kaynakta sayı olan ölçütler için kullanılır:
FAO (2013) Good Agricultural Practices for greenhouse vegetable crops: Principles for
Mediterranean climate areas, Bölüm 2 "Greenhouse site selection":
- Yılın en kısa üç ayında günlük en az yaklaşık 8,5 MJ/m² güneş ışınımı.
- Aynı üç ayda toplam en az 500-550 saat ışık (günde yaklaşık 6 saat). Burada ERA5
  güneşlenme süresiyle karşılaştırılır; bu bir yaklaşımdır.
- Ortalama sıcaklık: kıyıda 17-27 °C, iç bölgede 17-22 °C uygun; iklim denetimi olmayan
  seralar için sınırlar kıyıda 12-22 °C, iç bölgede 12-17 °C. Bitkiler dondan kalıcı zarar
  görür (sayısal don eşiği verilmez).
Yağış, su ihtiyacı (ET0) ve rüzgâr hamlesi için kaynakta eşik yok; bilgi olarak verilir.
"""
import json
import urllib.parse
import urllib.request
from collections import defaultdict

from app.dogrulama.ruzgar_gecmisi import ADRES

GUNLUK = ["precipitation_sum", "temperature_2m_min", "temperature_2m_max", "temperature_2m_mean",
          "sunshine_duration", "shortwave_radiation_sum", "wind_gusts_10m_max", "et0_fao_evapotranspiration"]
AY_ADLARI = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim",
             "Kasım", "Aralık"]
KISA_UC_AY = (11, 12, 1)  # Kuzey yarımküre
FAO_KAYNAK_ID = "fao2013_sera"


def istek_adresi(enlem: float, boylam: float, bas: str = "2023-01-01", bit: str = "2025-12-31") -> str:
    q = {"latitude": round(enlem, 1), "longitude": round(boylam, 1), "start_date": bas, "end_date": bit,
         "daily": ",".join(GUNLUK), "wind_speed_unit": "ms", "timezone": "auto"}
    return ADRES + "?" + urllib.parse.urlencode(q)


def _ort(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def ozetle(yanit: dict) -> dict:
    g = yanit.get("daily") or {}
    tarihler = g.get("time") or []
    if not tarihler:
        return {"var": False, "neden": "Yanıtta günlük iklim verisi yok."}
    yillar = sorted({t[:4] for t in tarihler})
    n_yil = len(yillar)
    ay_sicak = defaultdict(list)
    yillik_yagis, yillik_et0 = defaultdict(float), defaultdict(float)
    don, kis_rad, kis_gunes, hamle = 0, [], 0.0, []
    for i, t in enumerate(tarihler):
        yil, ay = t[:4], int(t[5:7])
        deger = lambda ad: (g.get(ad) or [None] * len(tarihler))[i]
        if deger("precipitation_sum") is not None:
            yillik_yagis[yil] += deger("precipitation_sum")
        if deger("et0_fao_evapotranspiration") is not None:
            yillik_et0[yil] += deger("et0_fao_evapotranspiration")
        if deger("temperature_2m_min") is not None and deger("temperature_2m_min") < 0:
            don += 1
        if deger("temperature_2m_mean") is not None:
            ay_sicak[ay].append(deger("temperature_2m_mean"))
        if ay in KISA_UC_AY:
            if deger("shortwave_radiation_sum") is not None:
                kis_rad.append(deger("shortwave_radiation_sum"))
            if deger("sunshine_duration") is not None:
                kis_gunes += deger("sunshine_duration") / 3600
        if deger("wind_gusts_10m_max") is not None:
            hamle.append(deger("wind_gusts_10m_max"))
    aylik = {ay: round(_ort(v), 1) for ay, v in ay_sicak.items() if _ort(v) is not None}
    soguk_ay = min(aylik, key=aylik.get) if aylik else None
    yuvarla = lambda x, n=0: None if x is None else round(x, n)
    return {
        "var": True, "yillar": yillar,
        "yillik_yagis_mm": yuvarla(_ort(list(yillik_yagis.values()))),
        "yillik_et0_mm": yuvarla(_ort(list(yillik_et0.values()))),
        "don_gunu_yilda": round(don / n_yil, 1),
        "aylik_ortalama_sicaklik": {AY_ADLARI[a - 1]: aylik[a] for a in sorted(aylik)},
        "en_soguk_ay": AY_ADLARI[soguk_ay - 1] if soguk_ay else None,
        "en_soguk_ay_ortalama": aylik.get(soguk_ay) if soguk_ay else None,
        "kis_gunluk_isinim_mj": yuvarla(_ort(kis_rad), 1),
        "kis_gunes_saati": round(kis_gunes / n_yil) if kis_gunes else None,
        "en_yuksek_hamle_ms": yuvarla(max(hamle) if hamle else None, 1),
    }


def _kriter(ad, deger, esik, durum, aciklama):
    return {"ad": ad, "deger": deger, "esik": esik, "durum": durum, "aciklama": aciklama}


def sera_degerlendir(o: dict, gp_sinifi: int | None = None) -> list[dict]:
    """FAO (2013) eşikleriyle karşılaştırma. durum: uygun | sinirda | zayif | bilgi."""
    if not o.get("var"):
        return []
    k = []
    r = o.get("kis_gunluk_isinim_mj")
    if r is not None:
        k.append(_kriter("Kışın günlük güneş ışınımı (Kasım-Ocak)", f"{r} MJ/m²", "en az yaklaşık 8,5 MJ/m²",
                         "uygun" if r >= 8.5 else "zayif",
                         "Kısa günlerde bitkinin ışık ihtiyacı."))
    s = o.get("kis_gunes_saati")
    if s is not None:
        k.append(_kriter("Kasım-Ocak güneşlenme süresi", f"{s} saat", "en az 500-550 saat",
                         "uygun" if s >= 550 else ("sinirda" if s >= 500 else "zayif"),
                         "Kaynak 'ışık saati' diyor; burada güneşlenme süresiyle yaklaşık karşılaştırılıyor."))
    c = o.get("en_soguk_ay_ortalama")
    if c is not None:
        k.append(_kriter(f"En soğuk ayın ortalaması ({o['en_soguk_ay']})", f"{c} °C",
                         "iklim denetimi olmayan serada ortalama en az 12 °C (kıyı ve iç bölge)",
                         "uygun" if c >= 12 else "zayif",
                         "Kaynak genel ortalama sıcaklıktan söz ediyor; burada en soğuk ayla karşılaştırılıyor. Altındaysa ısıtma gerekir."))
    d = o.get("don_gunu_yilda")
    if d is not None:
        k.append(_kriter("Don günü (yılda ortalama)", f"{d} gün", "kaynakta sayı yok; bitkiler donda kalıcı zarar görür",
                         "bilgi", "Don günleri ısıtma ya da don koruması gerektirir."))
    y, e = o.get("yillik_yagis_mm"), o.get("yillik_et0_mm")
    if y is not None:
        fark = f"; yıllık su ihtiyacı göstergesi (ET0) {e} mm" if e is not None else ""
        k.append(_kriter("Yıllık yağış", f"{y} mm{fark}", "kaynakta eşik yok", "bilgi",
                         "Sera içi yağmur almaz; sulama suyu kaynağı ayrıca gerekir. Yağmur suyu hasadı için çatı yağışı fikir verir."))
    h = o.get("en_yuksek_hamle_ms")
    if h is not None:
        ek = f"; ağacın Griggs-Putnam sınıfı {gp_sinifi}" if gp_sinifi is not None else ""
        k.append(_kriter("Son yıllardaki en kuvvetli rüzgâr hamlesi", f"{h} m/s{ek}",
                         "kaynakta eşik yok; yapı hesabı mühendis işidir", "bilgi",
                         "Kuvvetli ve sürekli rüzgârda rüzgâr kırıcı ve sağlam taşıyıcı gerekir."))
    return k


def cek(enlem: float, boylam: float, zaman_asimi: float = 30) -> dict:
    """Ağ çağrısı. DENENMEDİ; bkz. modül notu."""
    with urllib.request.urlopen(istek_adresi(enlem, boylam), timeout=zaman_asimi) as r:
        return ozetle(json.loads(r.read().decode("utf-8")))
