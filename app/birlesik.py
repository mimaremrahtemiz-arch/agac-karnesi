"""Birden çok ağaçtan tek bir yer karnesi.

Tek ağaç yanıltabilir (budama, binanın rüzgâr gölgesi, tek yönlü ışık). Aynı yerdeki
3-5 ağacın karnesi birleştirilince hem aralık daralır hem de tutarsız ağaç görünür olur.
Model çağrılmaz; yalnız daha önce çıkmış karneler birleştirilir.

- Hız: yalnız hız aralığı olan karneler kullanılır. Aralıkların kesişimi varsa o verilir;
  yoksa en düşük alt ile en yüksek üst arasındaki geniş aralık verilir ve güven düşer.
- Yön: rüzgârın geldiği yönlerin güvenle ağırlıklı dairesel ortalaması. Bileşke uzunluğu
  (0-1) yönlerin ne kadar örtüştüğünü gösterir.
- Güven: ağaç sayısı, aralık kesişimi ve yön tutarlılığından kodla hesaplanır.
"""
import math

from app.ruzgar.yon import YON_DEN, YEREL_RUZGARLAR, _indeks, aci_farki, normalle

AGIRLIK = {"dusuk": 1.0, "orta": 2.0, "yuksek": 3.0}
GUVEN_SIRASI = ["dusuk", "orta", "yuksek"]
YON_TUTARLILIK_ESIGI = 0.7   # bileşke uzunluğu bunun altındaysa yönler dağınık sayılır
AYKIRI_ACI = 90              # ortalamadan bu kadar sapan ağaç ayrıca belirtilir


def _hiz_birlestir(karneler: list[dict]) -> dict:
    araliklar = []
    for i, k in enumerate(karneler):
        h = k["ruzgar"]["hiz"]
        if h.get("alt_ms") is not None:
            ust = h["ust_ms"] if h.get("ust_ms") is not None else math.inf
            araliklar.append((i, h["alt_ms"], ust, h["sinif"]))
    if not araliklar:
        return {"hesaplandi": False, "kullanilan_agac": 0,
                "metin": "Hiçbir ağaçta hız aralığı veren bir sınıf okunmadı."}
    alt = max(a[1] for a in araliklar)
    ust = min(a[2] for a in araliklar)
    kesisim = alt <= ust
    if not kesisim:
        alt = min(a[1] for a in araliklar)
        ust = max(a[2] for a in araliklar)
    ust_metin = None if ust == math.inf else round(ust, 1)
    siniflar = sorted(a[3] for a in araliklar)
    metin = (f"yaklaşık {alt} m/s ve üzeri" if ust_metin is None else f"yaklaşık {alt}-{ust_metin} m/s")
    return {
        "hesaplandi": True,
        "kullanilan_agac": len(araliklar),
        "alt_ms": alt,
        "ust_ms": ust_metin,
        "kesisim": kesisim,
        "siniflar": siniflar,
        "sinif_farki": siniflar[-1] - siniflar[0],
        "metin": metin if kesisim else metin + " (ağaçların aralıkları örtüşmüyor, geniş aralık verildi)",
    }


def _yon_birlestir(karneler: list[dict]) -> dict:
    noktalar = []
    for i, k in enumerate(karneler):
        y = k["ruzgar"]["yon"]
        if y.get("hesaplandi"):
            noktalar.append((i, y["ruzgar_geldigi_derece"], AGIRLIK[k["ruzgar"]["guven"]]))
    if not noktalar:
        return {"hesaplandi": False, "kullanilan_agac": 0, "metin": "Hiçbir ağaçta yön hesaplanamadı."}
    toplam = sum(w for _, _, w in noktalar)
    x = sum(w * math.cos(math.radians(d)) for _, d, w in noktalar) / toplam
    y = sum(w * math.sin(math.radians(d)) for _, d, w in noktalar) / toplam
    r = math.hypot(x, y)
    if r < 1e-6:
        return {"hesaplandi": False, "kullanilan_agac": len(noktalar), "bileske": 0.0, "tutarli": False,
                "metin": "Ağaçlar birbirini götüren yönlere eğiliyor; ortak yön çıkmadı."}
    ort = normalle(math.degrees(math.atan2(y, x)))
    aykiri = [i for i, d, _ in noktalar if aci_farki(d, ort) > AYKIRI_ACI]
    tutarli = r >= YON_TUTARLILIK_ESIGI
    metin = f"Hâkim rüzgâr {YON_DEN[_indeks(ort)]} ({YEREL_RUZGARLAR[_indeks(ort)]}) esiyor, yaklaşık {ort:.0f}°."
    if not tutarli:
        metin += " Ağaçların yönleri dağınık; yön güvenilir değil."
    return {"hesaplandi": True, "kullanilan_agac": len(noktalar), "ruzgar_geldigi_derece": ort,
            "bileske": round(r, 2), "tutarli": tutarli, "aykiri_agaclar": aykiri, "metin": metin}


def _guven(adet: int, hiz: dict, yon: dict, tek_guvenler: list[str]) -> tuple[str, list[str]]:
    seviye = max(GUVEN_SIRASI.index(g) for g in tek_guvenler)
    nedenler = []
    if adet >= 3 and hiz.get("kesisim") and hiz.get("sinif_farki", 9) <= 1 and yon.get("tutarli"):
        seviye = min(seviye + 1, 2)
        nedenler.append(f"{adet} ağaç birbiriyle tutarlı.")
    if hiz.get("hesaplandi") and not hiz.get("kesisim"):
        seviye -= 1
        nedenler.append("Ağaçların hız aralıkları örtüşmüyor.")
    if yon.get("tutarli") is False:
        seviye -= 1
        nedenler.append("Ağaçların gösterdiği yönler dağınık.")
    if adet < 3:
        nedenler.append("Üçten az ağaç; tek ağaç kadar güvenilir.")
    return GUVEN_SIRASI[max(seviye, 0)], nedenler


def birlestir(karneler: list[dict]) -> dict:
    if not karneler:
        raise ValueError("En az bir karne gerekli.")
    hiz = _hiz_birlestir(karneler)
    yon = _yon_birlestir(karneler)
    guven, nedenler = _guven(len(karneler), hiz, yon, [k["ruzgar"]["guven"] for k in karneler])
    return {
        "agac_sayisi": len(karneler),
        "hiz": hiz,
        "yon": yon,
        "guven": guven,
        "guven_nedenleri": nedenler,
        "agaclar": [{"sira": i, "sinif": k["ruzgar"]["hiz"]["sinif"], "guven": k["ruzgar"]["guven"],
                     "yon_derece": k["ruzgar"]["yon"].get("ruzgar_geldigi_derece")} for i, k in enumerate(karneler)],
        "uyari": "Birleşik karne de bir tahmindir; aynı yerdeki ağaçlardan çıkarılmalıdır.",
    }
