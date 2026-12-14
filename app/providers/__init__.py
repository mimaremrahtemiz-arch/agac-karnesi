"""Sağlayıcı seçimi: AGAC_SAGLAYICI ortam değişkeni (mock | anthropic). Varsayılan mock."""
import os

from app.providers.base import GorselSaglayici, SaglayiciHatasi

SAGLAYICILAR = {
    "mock": "app.providers.mock:MockSaglayici",
    "anthropic": "app.providers.anthropic_saglayici:AnthropicSaglayici",
}


def saglayici_al(ad: str | None = None) -> GorselSaglayici:
    ad = (ad or os.environ.get("AGAC_SAGLAYICI", "mock")).strip().lower()
    if ad not in SAGLAYICILAR:
        raise SaglayiciHatasi(f"Bilinmeyen sağlayıcı: {ad}. Seçenekler: {', '.join(SAGLAYICILAR)}")
    modul_adi, sinif_adi = SAGLAYICILAR[ad].split(":")
    import importlib

    return getattr(importlib.import_module(modul_adi), sinif_adi)()


__all__ = ["saglayici_al", "GorselSaglayici", "SaglayiciHatasi", "SAGLAYICILAR"]
