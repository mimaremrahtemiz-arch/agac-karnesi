"""Görsel modelden beklenen yapılandırılmış çıktıların şemaları.

İki biçim var:
- RUZGAR_SEMASI / LIKEN_SEMASI: modele gönderilen JSON şeması (structured output).
- RuzgarOkuma / LikenOkuma: dönen JSON'u doğrulayan Pydantic modelleri.
İkisini birlikte değiştir; tests/test_temel.py ikisinin alanlarının eşleştiğini kontrol eder.
"""
from typing import List, Literal

from pydantic import BaseModel, Field

Guven = Literal["dusuk", "orta", "yuksek"]
EgilmeYonu = Literal["sol", "sag", "kameraya_dogru", "kameradan_uzaga", "yok", "belirsiz"]
AgacGrubu = Literal["igne_yaprakli", "genis_yaprakli", "belirsiz"]
Kaplama = Literal["0", "1-5", "5-25", "25-50", "50+"]
BuyumeFormu = Literal["kabuksu", "yaprakli", "calimsi"]

GUVEN_DEGERLERI = ["dusuk", "orta", "yuksek"]


class RuzgarOkuma(BaseModel):
    agac_gorunuyor: bool
    agac_grubu: AgacGrubu
    budanmis_ya_da_sekillendirilmis: bool
    gp_sinifi: int = Field(ge=0, le=7)
    gp_gerekce: str
    egilme_yonu_goruntude: EgilmeYonu
    gorsel_guven: Guven
    uyarilar: List[str] = []


class LikenOkuma(BaseModel):
    kabuk_gorunuyor: bool
    liken_var: bool
    kaplama_yuzde: Kaplama
    buyume_formlari: List[BuyumeFormu] = []
    tur_tahminleri: List[str] = []
    gorsel_guven: Guven
    uyarilar: List[str] = []


RUZGAR_SEMASI = {
    "type": "object",
    "properties": {
        "agac_gorunuyor": {"type": "boolean"},
        "agac_grubu": {"type": "string", "enum": ["igne_yaprakli", "genis_yaprakli", "belirsiz"]},
        "budanmis_ya_da_sekillendirilmis": {"type": "boolean"},
        "gp_sinifi": {"type": "integer", "enum": [0, 1, 2, 3, 4, 5, 6, 7]},
        "gp_gerekce": {"type": "string"},
        "egilme_yonu_goruntude": {
            "type": "string",
            "enum": ["sol", "sag", "kameraya_dogru", "kameradan_uzaga", "yok", "belirsiz"],
        },
        "gorsel_guven": {"type": "string", "enum": GUVEN_DEGERLERI},
        "uyarilar": {"type": "array", "items": {"type": "string"}},
    },
    "required": [
        "agac_gorunuyor", "agac_grubu", "budanmis_ya_da_sekillendirilmis", "gp_sinifi",
        "gp_gerekce", "egilme_yonu_goruntude", "gorsel_guven", "uyarilar",
    ],
    "additionalProperties": False,
}

LIKEN_SEMASI = {
    "type": "object",
    "properties": {
        "kabuk_gorunuyor": {"type": "boolean"},
        "liken_var": {"type": "boolean"},
        "kaplama_yuzde": {"type": "string", "enum": ["0", "1-5", "5-25", "25-50", "50+"]},
        "buyume_formlari": {
            "type": "array",
            "items": {"type": "string", "enum": ["kabuksu", "yaprakli", "calimsi"]},
        },
        "tur_tahminleri": {"type": "array", "items": {"type": "string"}},
        "gorsel_guven": {"type": "string", "enum": GUVEN_DEGERLERI},
        "uyarilar": {"type": "array", "items": {"type": "string"}},
    },
    "required": [
        "kabuk_gorunuyor", "liken_var", "kaplama_yuzde", "buyume_formlari",
        "tur_tahminleri", "gorsel_guven", "uyarilar",
    ],
    "additionalProperties": False,
}
