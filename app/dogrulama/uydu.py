"""Konumdaki bitki örtüsü ve su: Sentinel-2 L2A ile NDVI ve NDWI (son 12 ay).

DURUM: Canlı servise karşı DENENMEDİ. Bu ortamın ağı STAC ve görüntü sunucularına
izin vermiyor; rasterio da kurulu değil. İndeks hesabı ve aylık özet birim testiyle sınandı.
Açmak için: AGAC_UYDU=acik ve `pip install rasterio` (BSD-3).

Kaynak: Earth Search STAC (Element 84, ücretsiz, anahtarsız), koleksiyon sentinel-2-l2a,
bantlar green (B3), red (B4), nir (B8), sahne sınıflaması scl. Veri: Copernicus Sentinel-2,
ekranda "Contains modified Copernicus Sentinel data [yıl]" yazılır.

Formüller:
- NDVI = (NIR - Kırmızı) / (NIR + Kırmızı)  (Tucker 1979). Yeşil bitki örtüsü arttıkça büyür.
- NDWI = (Yeşil - NIR) / (Yeşil + NIR)      (McFeeters 1996). Açık su pozitif değer verir;
  0,3 eşiği yanlış alarmı azaltmak için önerilmiştir (McFeeters 2013).
Bulut, gölge ve kar pikselleri SCL ile ayıklanır; yalnız bitki (4), çıplak toprak (5) ve
su (6) sınıfları kullanılır. Nokta etrafında 3x3 piksel (yaklaşık 30 m x 30 m) ortalanır.
"""
import json
import os
import urllib.request
from datetime import date, timedelta

STAC = "https://earth-search.aws.element84.com/v1/search"
GECERLI_SCL = {4, 5, 6}
SU_ESIGI = 0.3


def acik_mi() -> bool:
    return os.environ.get("AGAC_UYDU", "kapali").lower() == "acik"


def indeks(a: float, b: float) -> float | None:
    if a is None or b is None or (a + b) == 0:
        return None
    return round((a - b) / (a + b), 3)


def ndvi(red, nir):
    return indeks(nir, red)


def ndwi(green, nir):
    return indeks(green, nir)


def aylik_ozet(olcumler: list[dict]) -> dict:
    """olcumler: [{"tarih": "2025-06-14", "ndvi": .., "ndwi": ..}] -> ay ay özet ve yorum."""
    gecerli = [o for o in olcumler if o.get("ndvi") is not None]
    if not gecerli:
        return {"var": False, "metin": "Bulutsuz uydu görüntüsü bulunamadı."}
    aylar = {}
    for o in sorted(gecerli, key=lambda o: o["tarih"]):
        aylar.setdefault(o["tarih"][:7], o)
    seri = [{"ay": k, "ndvi": v["ndvi"], "ndwi": v["ndwi"]} for k, v in aylar.items()]
    ndviler = [x["ndvi"] for x in seri]
    su_aylari = [x["ay"] for x in seri if x["ndwi"] is not None and x["ndwi"] >= SU_ESIGI]
    metin = (f"{len(seri)} bulutsuz ayda NDVI en düşük {min(ndviler)}, en yüksek {max(ndviler)}.")
    if su_aylari:
        metin += f" {len(su_aylari)} ayda NDWI su eşiğinin (0,3) üstünde: noktada açık su ya da su birikmesi olabilir."
    else:
        metin += " NDWI hiçbir ayda su eşiğine (0,3) ulaşmadı: noktada açık su görülmedi."
    return {"var": True, "seri": seri, "ndvi_en_dusuk": min(ndviler), "ndvi_en_yuksek": max(ndviler),
            "su_gorulen_aylar": su_aylari, "metin": metin,
            "atif": f"Contains modified Copernicus Sentinel data {seri[-1]['ay'][:4]}"}


def _stac_ara(enlem, boylam, bas, bit, bulut=20):
    govde = {"collections": ["sentinel-2-l2a"], "intersects": {"type": "Point", "coordinates": [boylam, enlem]},
             "datetime": f"{bas}T00:00:00Z/{bit}T23:59:59Z", "limit": 100,
             "query": {"eo:cloud_cover": {"lt": bulut}}}
    istek = urllib.request.Request(STAC, data=json.dumps(govde).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(istek, timeout=30) as r:
        return json.loads(r.read().decode("utf-8")).get("features", [])


def _ofset(ozellikler: dict) -> int:
    # 25 Ocak 2022'den (işleme sürümü 04.00) sonra L2A değerlerine +1000 eklenir.
    if ozellikler.get("earthsearch:boa_offset_applied"):
        return 0
    return 1000 if str(ozellikler.get("s2:processing_baseline", "00.00")) >= "04.00" else 0


def _oku_nokta(href, enlem, boylam, pencere=1):
    import rasterio
    from rasterio.warp import transform
    from rasterio.windows import Window
    with rasterio.open(href) as ds:
        xs, ys = transform("EPSG:4326", ds.crs, [boylam], [enlem])
        satir, sutun = ds.index(xs[0], ys[0])
        w = Window(sutun - pencere, satir - pencere, 2 * pencere + 1, 2 * pencere + 1)
        return ds.read(1, window=w).astype(float)


def cek(enlem: float, boylam: float, ay_sayisi: int = 12, en_fazla_sahne: int = 12) -> dict:
    """Ağ ve rasterio gerektirir. DENENMEDİ; bkz. modül notu."""
    try:
        import rasterio  # noqa: F401
    except ImportError:
        return {"var": False, "metin": "Uydu analizi için rasterio kurulu değil (pip install rasterio)."}
    bit = date.today()
    bas = bit - timedelta(days=30 * ay_sayisi)
    sahneler = _stac_ara(enlem, boylam, bas.isoformat(), bit.isoformat())
    ayda_bir = {}
    for s in sorted(sahneler, key=lambda s: s["properties"].get("eo:cloud_cover", 100)):
        ayda_bir.setdefault(s["properties"]["datetime"][:7], s)
    olcumler = []
    for ay in sorted(ayda_bir)[-en_fazla_sahne:]:
        s = ayda_bir[ay]
        a, ofset = s["assets"], _ofset(s["properties"])
        try:
            scl = _oku_nokta(a["scl"]["href"], enlem, boylam, pencere=0)[0, 0]
            if int(scl) not in GECERLI_SCL:
                continue
            g, r, n = (float((_oku_nokta(a[b]["href"], enlem, boylam) - ofset).mean()) for b in ("green", "red", "nir"))
        except Exception:
            continue
        olcumler.append({"tarih": s["properties"]["datetime"][:10], "ndvi": ndvi(r, n), "ndwi": ndwi(g, n)})
    return aylik_ozet(olcumler)
