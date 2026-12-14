"""Ortak rüzgâr haritası: kullanıcıların onayıyla eklenen ağaç okumaları.

Her ağaç küçük bir istasyondur. Aynı hücredeki (0,1° x 0,1°, yaklaşık 10 km) okumalar
birlesik.birlestir() ile tek hücre karnesine dönüşür; harita bu hücreleri gösterir.

Saklanan: yalnız hücre koordinatı (0,1°'ye yuvarlanmış), Griggs-Putnam sınıfı ve hız
aralığı, rüzgârın geldiği yön, güven, varsa liken hava sınıfı ve kayıt tarihi.
Saklanmayan: fotoğraf, tam konum, kişi bilgisi, cihaz bilgisi.
Kayıt yalnız kullanıcı "Haritaya ekle" düğmesine basınca yapılır.
Dosya: data/harita_okumalar.jsonl (AGAC_HARITA_DOSYA ile değişir). Git'e eklenmez.
"""
import json
import math
import os
import threading
from datetime import datetime, timezone
from pathlib import Path

from app.birlesik import birlestir
from app.veri import VERI

HUCRE = 1  # ondalık basamak, 0,1°
_kilit = threading.Lock()


def dosya() -> Path:
    return Path(os.environ.get("AGAC_HARITA_DOSYA", VERI / "harita_okumalar.jsonl"))


def kayit_olustur(karne: dict) -> dict:
    konum = karne.get("konum")
    if not konum:
        raise ValueError("Konumsuz karne haritaya eklenemez.")
    r = karne["ruzgar"]
    liken = karne.get("liken")
    return {
        "enlem": round(float(konum["enlem"]), HUCRE),
        "boylam": round(float(konum["boylam"]), HUCRE),
        "sinif": int(r["hiz"]["sinif"]),
        "alt_ms": r["hiz"].get("alt_ms"),
        "ust_ms": r["hiz"].get("ust_ms"),
        "yon_derece": r["yon"].get("ruzgar_geldigi_derece") if r["yon"].get("hesaplandi") else None,
        "guven": r["guven"],
        "onaylandi": bool(karne.get("onaylandi")),
        "hava_sinifi": liken["hava"]["sinif"] if liken else None,
        "tarih": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    }


def ekle(karne: dict) -> dict:
    kayit = kayit_olustur(karne)
    with _kilit:
        dosya().parent.mkdir(parents=True, exist_ok=True)
        with open(dosya(), "a", encoding="utf-8") as f:
            f.write(json.dumps(kayit, ensure_ascii=False) + "\n")
    return kayit


def kayitlar() -> list[dict]:
    if not dosya().exists():
        return []
    sonuc = []
    with open(dosya(), encoding="utf-8") as f:
        for satir in f:
            try:
                sonuc.append(json.loads(satir))
            except json.JSONDecodeError:
                continue
    return sonuc


def _karne_bicimi(k: dict) -> dict:
    """Saklanan kaydı birlestir()'in beklediği karne biçimine çevirir."""
    return {"ruzgar": {
        "hiz": {"sinif": k["sinif"], "alt_ms": k["alt_ms"], "ust_ms": k["ust_ms"]},
        "yon": ({"hesaplandi": True, "ruzgar_geldigi_derece": k["yon_derece"]}
                if k.get("yon_derece") is not None else {"hesaplandi": False}),
        "guven": k["guven"],
    }}


def hucreler() -> list[dict]:
    gruplar: dict[tuple, list] = {}
    for k in kayitlar():
        gruplar.setdefault((k["enlem"], k["boylam"]), []).append(k)
    sonuc = []
    for (enlem, boylam), ks in sorted(gruplar.items()):
        b = birlestir([_karne_bicimi(k) for k in ks])
        hava = [k["hava_sinifi"] for k in ks if k.get("hava_sinifi")]
        sonuc.append({
            "enlem": enlem, "boylam": boylam, "agac_sayisi": len(ks),
            "onayli_agac": sum(1 for k in ks if k.get("onaylandi")),
            "hiz": b["hiz"], "yon": b["yon"], "guven": b["guven"], "guven_nedenleri": b["guven_nedenleri"],
            "hava_siniflari": {s: hava.count(s) for s in sorted(set(hava))},
        })
    return sonuc


def _mesafe_km(e1, b1, e2, b2):
    p1, p2 = math.radians(e1), math.radians(e2)
    a = (math.sin((p2 - p1) / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(math.radians(b2 - b1) / 2) ** 2)
    return 2 * 6371.0 * math.asin(math.sqrt(a))


def yakin_hucreler(enlem: float, boylam: float, km: float = 25.0) -> list[dict]:
    sonuc = []
    for h in hucreler():
        d = _mesafe_km(enlem, boylam, h["enlem"], h["boylam"])
        if d <= km:
            sonuc.append({**h, "mesafe_km": round(d, 1)})
    return sorted(sonuc, key=lambda h: h["mesafe_km"])
