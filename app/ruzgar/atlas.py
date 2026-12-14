"""Global Wind Atlas (GWA) karşılaştırması: BAŞLANGIÇ SÜRÜMÜ (stub).

Şimdilik GWA değerleri data/gwa_noktalar.csv dosyasına ELLE girilir:
  globalwindatlas.info sitesinde noktayı aç, "Mean Wind Speed" değerini ve yüksekliği
  (ör. 10 m) yaz, erişim tarihini ekle. Değer uydurma; boş bırakılan nokta karşılaştırılmaz.
Lisans: GWA verisi CC BY 4.0; sunumda "Global Wind Atlas 3.0, DTU ve Dünya Bankası" diye kaynak göster.

İsteğe bağlı: GWA'nın indirilebilir GeoTIFF katmanı varsa AGAC_GWA_TIF ortam değişkenine
yolunu yaz ve `pip install rasterio` kur (rasterio BSD-3 lisanslı). Kurulu değilse bu yol atlanır.
"""
import csv
import math
import os

from app.veri import VERI, kaynaklar

YAKINLIK_KM = 5.0


def _mesafe_km(e1, b1, e2, b2):
    r = 6371.0
    p1, p2 = math.radians(e1), math.radians(e2)
    dp, dl = p2 - p1, math.radians(b2 - b1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _csv_noktalar():
    yol = VERI / "gwa_noktalar.csv"
    with open(yol, encoding="utf-8") as f:
        for satir in csv.DictReader(f):
            try:
                yield {
                    "ad": satir["ad"],
                    "enlem": float(satir["enlem"]),
                    "boylam": float(satir["boylam"]),
                    "yukseklik_m": float(satir["yukseklik_m"]),
                    "ortalama_hiz_ms": float(satir["ortalama_hiz_ms"]),
                    "erisim_tarihi": satir.get("erisim_tarihi", ""),
                }
            except (ValueError, KeyError, TypeError):
                continue


def _tif_degeri(enlem, boylam):
    yol = os.environ.get("AGAC_GWA_TIF")
    if not yol:
        return None
    try:
        import rasterio
    except ImportError:
        return None
    with rasterio.open(yol) as ds:
        deger = next(ds.sample([(boylam, enlem)]))[0]
    if deger is None or (isinstance(deger, float) and math.isnan(deger)) or deger <= 0:
        return None
    return {"ad": "GeoTIFF katmanı", "ortalama_hiz_ms": round(float(deger), 2),
            "yukseklik_m": float(os.environ.get("AGAC_GWA_TIF_YUKSEKLIK", "10")), "mesafe_km": 0.0}


def atlas_degeri(enlem: float | None, boylam: float | None) -> dict | None:
    if enlem is None or boylam is None:
        return None
    en_yakin = None
    for n in _csv_noktalar():
        d = _mesafe_km(enlem, boylam, n["enlem"], n["boylam"])
        if d <= YAKINLIK_KM and (en_yakin is None or d < en_yakin["mesafe_km"]):
            en_yakin = {**n, "mesafe_km": round(d, 2)}
    return en_yakin or _tif_degeri(enlem, boylam)


def karsilastir(gp_aralik: dict, enlem: float | None, boylam: float | None) -> dict:
    deger = atlas_degeri(enlem, boylam)
    if deger is None:
        return {"var": False, "metin": "Bu konum için atlas değeri girilmemiş (data/gwa_noktalar.csv)."}
    v, alt, ust = deger["ortalama_hiz_ms"], gp_aralik["alt_ms"], gp_aralik["ust_ms"]
    if alt is None:
        uyum, fark = None, None
    elif v < alt:
        uyum, fark = False, round(v - alt, 1)
    elif ust is not None and v > ust:
        uyum, fark = False, round(v - ust, 1)
    else:
        uyum, fark = True, 0.0
    if uyum is None:
        metin = f"Atlas: {v} m/s ({deger['yukseklik_m']:.0f} m). Bu sınıfın aralığı olmadığı için karşılaştırılmadı."
    elif uyum:
        metin = f"Atlas: {v} m/s ({deger['yukseklik_m']:.0f} m). Ağacın gösterdiği aralığın içinde."
    else:
        metin = f"Atlas: {v} m/s ({deger['yukseklik_m']:.0f} m). Aralığın {abs(fark)} m/s {'altında' if fark < 0 else 'üstünde'}."
    return {
        "var": True, "deger": deger, "aralik_icinde": uyum, "fark_ms": fark, "metin": metin,
        "not": "Atlas bir bilgisayar modelidir ve ağaç yüksekliğindeki yerel etkileri kaçırabilir; birebir doğrulama değil, tutarlılık kontrolüdür.",
        "kaynaklar": kaynaklar(["gwa3"]),
    }
