"""Ağaç Karnesi akışı: model okuması -> doğrulama -> kodla hesap -> karne.

İki giriş noktası:
- karne_olustur(): fotoğraf(lar)ı modele okutur, sonra hesapla()'yı çağırır.
- hesapla(): model okumasını (ya da kullanıcının düzelttiği okumayı) karneye çevirir.
  İnsan onayı adımı bu fonksiyonu modelsiz çağırır.
Fotoğraflar diske yazılmaz; konum yalnız atlas karşılaştırması için bellekte kullanılır
ve karnede yaklaşık (0,1°, yaklaşık 10 km) gösterilir.
"""
from app.dogrulama import ruzgar_gecmisi
from app.liken.hava import hava_sinifi
from app.providers import GorselSaglayici
from app.ruzgar.atlas import karsilastir
from app.ruzgar.griggs_putnam import guven_hesapla, hiz_araligi
from app.ruzgar.yon import ruzgar_yonu
from app.semalar import LikenOkuma, RuzgarOkuma

KONUM_HASSASIYETI = 1  # ondalık basamak


def yaklasik_konum(enlem, boylam):
    if enlem is None or boylam is None:
        return None
    return {"enlem": round(enlem, KONUM_HASSASIYETI), "boylam": round(boylam, KONUM_HASSASIYETI),
            "not": "Konum yaklaşık gösterilir (yaklaşık 10 km)."}


def hesapla(ruzgar_okuma: dict, kamera_yonu: float | None = None, enlem: float | None = None,
            boylam: float | None = None, liken_okuma: dict | None = None, onaylandi: bool = False) -> dict:
    r = RuzgarOkuma.model_validate(ruzgar_okuma).model_dump()
    aralik = hiz_araligi(r["gp_sinifi"])
    guven, guven_nedenleri = guven_hesapla(
        r["gorsel_guven"], r["agac_grubu"], r["budanmis_ya_da_sekillendirilmis"], r["agac_gorunuyor"]
    )
    karne = {
        "surum": 1,
        "onaylandi": onaylandi,
        "ruzgar": {
            "okuma": r,
            "hiz": aralik,
            "yon": ruzgar_yonu(r["egilme_yonu_goruntude"], kamera_yonu),
            "guven": guven,
            "guven_nedenleri": guven_nedenleri,
            "atlas": karsilastir(aralik, enlem, boylam),
        },
        "liken": None,
        "konum": yaklasik_konum(enlem, boylam),
        "kamera_yonu_derece": kamera_yonu,
        "uyari": "Bu sonuç bir tahmindir; ölçüm direği ya da hava kalitesi istasyonunun yerini tutmaz.",
    }
    if liken_okuma is not None:
        l_ = LikenOkuma.model_validate(liken_okuma).model_dump()
        karne["liken"] = {"okuma": l_, "hava": hava_sinifi(l_)}
    return karne


def karne_olustur(saglayici: GorselSaglayici, agac: tuple[bytes, str], kabuk: tuple[bytes, str] | None = None,
                  kamera_yonu: float | None = None, enlem: float | None = None, boylam: float | None = None) -> dict:
    ruzgar_okuma = saglayici.oku("ruzgar", *agac)
    liken_okuma = saglayici.oku("liken", *kabuk) if kabuk else None
    karne = hesapla(ruzgar_okuma, kamera_yonu, enlem, boylam, liken_okuma)
    karne["saglayici"] = saglayici.bilgi()
    return karne


def gecmis_ekle(karne: dict, enlem: float | None, boylam: float | None) -> dict:
    """AGAC_GECMIS=acik ise geçmiş rüzgâr verisiyle bağımsız karşılaştırma ekler.
    Ağ hatası karneyi bozmaz; yalnız nedeni yazılır."""
    if not ruzgar_gecmisi.acik_mi():
        return karne
    if enlem is None or boylam is None:
        karne["ruzgar"]["gecmis"] = {"var": False, "metin": "Konum verilmediği için geçmiş veriyle karşılaştırılmadı."}
        return karne
    try:
        ozet = ruzgar_gecmisi.cek(enlem, boylam)
        karne["ruzgar"]["gecmis"] = ruzgar_gecmisi.karsilastir(ozet, karne["ruzgar"]["hiz"], karne["ruzgar"]["yon"])
    except Exception as e:  # ağ, zaman aşımı, beklenmeyen yanıt
        karne["ruzgar"]["gecmis"] = {"var": False, "metin": f"Geçmiş rüzgâr verisine ulaşılamadı ({type(e).__name__})."}
    return karne
