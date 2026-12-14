"""Görsel model sağlayıcılarının ortak arayüzü.

Yeni bir sağlayıcı eklemek için:
1. Bu klasöre yeni bir dosya aç, GorselSaglayici'dan türet.
2. oku() metodunu yaz: görüntü + görev adı al, şemaya uyan dict döndür.
3. providers/__init__.py içindeki SAGLAYICILAR sözlüğüne ekle.
API anahtarını yalnız ortam değişkeninden oku; koda yazma.
"""
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Literal

from app.semalar import LIKEN_SEMASI, RUZGAR_SEMASI

Gorev = Literal["ruzgar", "liken"]

PROMPT_KLASORU = Path(__file__).resolve().parent.parent / "prompts"

SEMALAR = {"ruzgar": RUZGAR_SEMASI, "liken": LIKEN_SEMASI}


def prompt_oku(gorev: Gorev) -> str:
    return (PROMPT_KLASORU / f"{gorev}.md").read_text(encoding="utf-8")


class SaglayiciHatasi(Exception):
    """Sağlayıcı çağrısı başarısız olduğunda kullanıcıya gösterilecek Türkçe mesajla fırlatılır."""


class GorselSaglayici(ABC):
    ad: str = "temel"

    @abstractmethod
    def oku(self, gorev: Gorev, goruntu: bytes, medya_turu: str) -> dict:
        """Görüntüyü okuyup SEMALAR[gorev] şemasına uyan bir dict döndürür."""

    def bilgi(self) -> dict:
        return {"ad": self.ad}
