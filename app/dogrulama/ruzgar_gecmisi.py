"""Geçmiş rüzgâr verisiyle bağımsız karşılaştırma (Open-Meteo Historical Weather API, ERA5).

DURUM: Canlı servise karşı DENENMEDİ. Bu kodu yazan ortamın ağı open-meteo.com'a izin
vermediği için yalnız yanıt ayrıştırma birim testiyle sınandı. Kendi bilgisayarınızda
AGAC_GECMIS=acik ile açın ve ilk sonucu elle kontrol edin.

Ne yapar: Ağacın yaklaşık konumu (0,1°'ye yuvarlanmış) için son N yılın saatlik 10 m
rüzgâr hızını ve yönünü çeker; yıllık ortalama hızı ve hâkim yönü (8 yönlü rüzgâr gülü)
hesaplar; ağacın okumasıyla karşılaştırır.

Sınırlar (karnede de yazılır):
- ERA5 yaklaşık 25 km (0,25°) çözünürlüklü bir yeniden analizdir; vadi, tepe ve kıyı etkisini
  kaçırabilir. Bu yüzden "doğrulama" değil "bağımsız karşılaştırma" denir.
- Griggs-Putnam aralıkları ağaç boyundaki rüzgâr için verilmiştir; ERA5 hızı 10 m içindir.
  Fark beklenir; sonuç uyum/uyumsuzluk sinyalidir, ölçüm değildir.
- Open-Meteo'nun ücretsiz API'si ticari olmayan kullanım içindir; veri CC BY 4.0'dır,
  kaynak gösterilir. API anahtarı gerekmez.
"""
import json
import math
import os
import urllib.parse
import urllib.request

from app.ruzgar.yon import YON_ADLARI, _indeks, aci_farki

ADRES = "https://archive-api.open-meteo.com/v1/archive"
KAYNAK = {
    "ad": "Open-Meteo Historical Weather API (ERA5 yeniden analizi)",
    "adres": "https://open-meteo.com/en/docs/historical-weather-api",
    "lisans": "CC BY 4.0 (veri); ücretsiz API ticari olmayan kullanım için",
}


def acik_mi() -> bool:
    return os.environ.get("AGAC_GECMIS", "kapali").lower() == "acik"


def istek_adresi(enlem: float, boylam: float, bas: str, bit: str) -> str:
    q = {
        "latitude": round(enlem, 1), "longitude": round(boylam, 1),
        "start_date": bas, "end_date": bit,
        "hourly": "wind_speed_10m,wind_direction_10m",
        "wind_speed_unit": "ms", "timezone": "UTC",
    }
    return ADRES + "?" + urllib.parse.urlencode(q)


def ozetle(yanit: dict) -> dict:
    """Open-Meteo saatlik yanıtından ortalama hız ve 8 yönlü rüzgâr gülü."""
    saatlik = yanit.get("hourly") or {}
    hizlar = saatlik.get("wind_speed_10m") or []
    yonler = saatlik.get("wind_direction_10m") or []
    ciftler = [(h, d) for h, d in zip(hizlar, yonler) if h is not None and d is not None]
    if not ciftler:
        return {"var": False, "neden": "Yanıtta rüzgâr verisi yok."}
    ortalama = sum(h for h, _ in ciftler) / len(ciftler)
    gul = [0.0] * 8
    for h, d in ciftler:
        gul[_indeks(d)] += h  # hızla ağırlıklı: aşındıran rüzgâr güçlü olandır
    toplam = sum(gul) or 1.0
    hakim = max(range(8), key=lambda i: gul[i])
    return {
        "var": True,
        "saat_sayisi": len(ciftler),
        "ortalama_hiz_ms": round(ortalama, 1),
        "hakim_yon": YON_ADLARI[hakim],
        "hakim_yon_derece": hakim * 45.0,
        "ruzgar_gulu_yuzde": {YON_ADLARI[i]: round(100 * gul[i] / toplam, 1) for i in range(8)},
    }


def karsilastir(ozet: dict, hiz: dict, yon: dict) -> dict:
    if not ozet.get("var"):
        return {"var": False, "metin": ozet.get("neden", "Geçmiş veri yok.")}
    sonuc = {"var": True, "ozet": ozet, "kaynak": KAYNAK,
             "not": "ERA5 10 m rüzgârı, yaklaşık 25 km (0,25°) çözünürlük; yerel etkileri kaçırabilir."}
    parcalar = []
    if hiz.get("alt_ms") is not None:
        ust = hiz.get("ust_ms") if hiz.get("ust_ms") is not None else math.inf
        icinde = hiz["alt_ms"] <= ozet["ortalama_hiz_ms"] <= ust
        sonuc["hiz_uyumlu"] = icinde
        parcalar.append(f"geçmiş ortalama {ozet['ortalama_hiz_ms']} m/s, ağacın aralığı "
                        f"{'içinde' if icinde else 'dışında'}")
    if yon.get("hesaplandi"):
        fark = aci_farki(yon["ruzgar_geldigi_derece"], ozet["hakim_yon_derece"])
        sonuc["yon_farki_derece"] = round(fark)
        sonuc["yon_uyumlu"] = fark <= 45
        parcalar.append(f"geçmiş hâkim yön {ozet['hakim_yon']}, ağaçla fark {fark:.0f}°")
    sonuc["metin"] = "; ".join(parcalar) + "." if parcalar else "Karşılaştırılacak okuma yok."
    return sonuc


def cek(enlem: float, boylam: float, yil: int = 3, son_tarih: str = "2025-12-31", zaman_asimi: float = 20) -> dict:
    """Ağ çağrısı. DENENMEDİ; bkz. modül notu."""
    bit_yil = int(son_tarih[:4])
    bas = f"{bit_yil - yil + 1}-01-01"
    with urllib.request.urlopen(istek_adresi(enlem, boylam, bas, son_tarih), timeout=zaman_asimi) as r:
        return ozetle(json.loads(r.read().decode("utf-8")))
