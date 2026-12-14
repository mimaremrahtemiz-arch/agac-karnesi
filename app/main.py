"""Web sunucusu. Çalıştırma: uvicorn app.main:app --reload  (README'ye bak)."""
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ValidationError

from app.goruntu import medya_turu
from app import harita
from app.birlesik import birlestir
from app.danisman import AMACLAR, danis
from app.karne import gecmis_ekle, hesapla, karne_olustur
from app.providers import SaglayiciHatasi, saglayici_al
from app.veri import json_oku

STATIK = Path(__file__).resolve().parent.parent / "static"
EN_BUYUK_BAYT = 10 * 1024 * 1024

app = FastAPI(title="Ağaç Karnesi", version="0.1.0")
app.mount("/static", StaticFiles(directory=STATIK), name="static")


async def _oku(dosya: UploadFile) -> tuple[bytes, str]:
    veri = await dosya.read()
    if not veri:
        raise HTTPException(400, "Boş dosya.")
    if len(veri) > EN_BUYUK_BAYT:
        raise HTTPException(413, "Fotoğraf 10 MB'tan büyük.")
    try:
        return veri, medya_turu(veri)
    except ValueError as e:
        raise HTTPException(415, str(e)) from e


def _yon(deger: float | None) -> float | None:
    if deger is None:
        return None
    if not 0 <= deger <= 360:
        raise HTTPException(422, "Pusula yönü 0-360 derece arasında olmalı.")
    return deger % 360


@app.get("/")
def ana_sayfa():
    return FileResponse(STATIK / "index.html")


@app.get("/harita")
def harita_sayfasi():
    return FileResponse(STATIK / "harita.html")


@app.get("/api/saglik")
def saglik():
    try:
        return {"durum": "hazir", "saglayici": saglayici_al().bilgi()}
    except SaglayiciHatasi as e:
        return {"durum": "saglayici_hatasi", "mesaj": str(e)}


@app.get("/api/olcek")
def olcek():
    return {"griggs_putnam": json_oku("griggs_putnam.json"), "kaynaklar": json_oku("kaynaklar.json")}


@app.post("/api/karne")
async def karne(
    agac_foto: UploadFile = File(...),
    kabuk_foto: UploadFile | None = File(None),
    kamera_yonu: float | None = Form(None),
    enlem: float | None = Form(None),
    boylam: float | None = Form(None),
):
    agac = await _oku(agac_foto)
    kabuk = await _oku(kabuk_foto) if kabuk_foto is not None and kabuk_foto.filename else None
    try:
        sonuc = karne_olustur(saglayici_al(), agac, kabuk, _yon(kamera_yonu), enlem, boylam)
    except SaglayiciHatasi as e:
        raise HTTPException(502, str(e)) from e
    except ValidationError as e:
        raise HTTPException(502, f"Model şemaya uymayan çıktı verdi: {e.error_count()} hata.") from e
    return gecmis_ekle(sonuc, enlem, boylam)


class HesaplaIstegi(BaseModel):
    ruzgar_okuma: dict
    liken_okuma: dict | None = None
    kamera_yonu: float | None = None
    enlem: float | None = None
    boylam: float | None = None


@app.post("/api/hesapla")
def yeniden_hesapla(istek: HesaplaIstegi):
    """İnsan onayı: kullanıcının düzelttiği okumayla karneyi modelsiz yeniden hesaplar."""
    try:
        sonuc = hesapla(istek.ruzgar_okuma, _yon(istek.kamera_yonu), istek.enlem, istek.boylam,
                        istek.liken_okuma, onaylandi=True)
    except ValidationError as e:
        raise HTTPException(422, f"Düzeltilen değerler geçersiz: {e.error_count()} hata.") from e
    return gecmis_ekle(sonuc, istek.enlem, istek.boylam)


class BirlestirIstegi(BaseModel):
    karneler: list[dict]


@app.post("/api/birlestir")
def yer_karnesi(istek: BirlestirIstegi):
    """Aynı yerdeki birkaç ağacın karnesini tek yer karnesinde birleştirir. Model çağrılmaz."""
    if not 1 <= len(istek.karneler) <= 20:
        raise HTTPException(422, "1 ile 20 arasında karne gönderin.")
    try:
        return birlestir(istek.karneler)
    except (KeyError, TypeError, ValueError) as e:
        raise HTTPException(422, "Karnelerden biri beklenen biçimde değil.") from e



class DanismanIstegi(BaseModel):
    karne: dict
    amac: str = "genel"
    enlem: float | None = None
    boylam: float | None = None


@app.post("/api/danisman")
def danisman(istek: DanismanIstegi):
    """Karneyi araçlarla bağımsız kaynaklara karşı sınar ve amaca göre karar notu yazar."""
    if istek.amac not in AMACLAR:
        raise HTTPException(422, "Amaç şunlardan biri olmalı: " + ", ".join(AMACLAR))
    try:
        return danis(istek.karne, istek.enlem, istek.boylam, istek.amac)
    except SaglayiciHatasi as e:
        raise HTTPException(502, str(e)) from e
    except (KeyError, TypeError) as e:
        raise HTTPException(422, "Karne beklenen biçimde değil.") from e


class HaritaIstegi(BaseModel):
    karne: dict


@app.post("/api/harita")
def haritaya_ekle(istek: HaritaIstegi):
    """Kullanıcının onayıyla yalnız hücre koordinatı ve okuma özetini saklar; fotoğraf saklanmaz."""
    try:
        return {"eklendi": harita.ekle(istek.karne)}
    except ValueError as e:
        raise HTTPException(422, str(e)) from e
    except (KeyError, TypeError) as e:
        raise HTTPException(422, "Karne beklenen biçimde değil.") from e


@app.get("/api/harita")
def harita_verisi():
    return {"hucreler": harita.hucreler(), "hucre_derece": 0.1}
