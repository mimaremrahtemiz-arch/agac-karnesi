"""Fotoğraftaki eğilme yönü + telefonun pusula yönü -> hâkim rüzgârın geldiği yön.

Ağacın tepesi rüzgâr ALTINA uzanır. Rüzgâr bunun tersinden, yani 180° karşıdan gelir.
Kamera yönü (H): telefonun arka kamerasının baktığı pusula yönü (0 = kuzey, 90 = doğu).
Çerçevede sağ = H + 90, sol = H - 90, kameradan uzağa = H, kameraya doğru = H + 180.
"""

KAYMA = {"kameradan_uzaga": 0, "sag": 90, "kameraya_dogru": 180, "sol": -90}

YON_ADLARI = ["Kuzey", "Kuzeydoğu", "Doğu", "Güneydoğu", "Güney", "Güneybatı", "Batı", "Kuzeybatı"]
YON_DEN = ["kuzeyden", "kuzeydoğudan", "doğudan", "güneydoğudan", "güneyden", "güneybatıdan", "batıdan", "kuzeybatıdan"]
YEREL_RUZGARLAR = ["Yıldız", "Poyraz", "Gündoğusu", "Keşişleme", "Kıble", "Lodos", "Günbatısı", "Karayel"]


def normalle(derece: float) -> float:
    return round(derece % 360, 1)


def _indeks(derece: float) -> int:
    return int(((derece % 360) + 22.5) // 45) % 8


def sekiz_yon(derece: float) -> tuple[str, str]:
    i = _indeks(derece)
    return YON_ADLARI[i], YEREL_RUZGARLAR[i]


def ruzgar_yonu(egilme: str, kamera_yonu: float | None) -> dict:
    if egilme in ("yok", "belirsiz") or egilme not in KAYMA:
        return {"hesaplandi": False, "neden": "Eğilme yönü görülmedi ya da belirsiz."}
    if kamera_yonu is None:
        return {"hesaplandi": False, "neden": "Telefonun pusula yönü girilmedi."}
    egilme_pusula = normalle(kamera_yonu + KAYMA[egilme])
    gelis = normalle(egilme_pusula + 180)
    ad, yerel = sekiz_yon(gelis)
    return {
        "hesaplandi": True,
        "agac_egildigi_derece": egilme_pusula,
        "ruzgar_geldigi_derece": gelis,
        "ruzgar_geldigi_yon": ad,
        "yerel_ad": yerel,
        "metin": f"Hâkim rüzgâr {YON_DEN[_indeks(gelis)]} ({yerel}) esiyor, yaklaşık {gelis:.0f}°.",
    }


def aci_farki(a: float, b: float) -> float:
    d = abs(a - b) % 360
    return min(d, 360 - d)
