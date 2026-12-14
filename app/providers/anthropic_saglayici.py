"""Claude görsel modeli ile okuma (resmi Anthropic Python SDK).

Kimlik bilgisi: ANTHROPIC_API_KEY ortam değişkeni ya da `ant auth login` profili.
SDK bunları kendisi bulur; anahtar koda yazılmaz, kullanıcıdan istenmez.

Ayarlar (ortam değişkeni):
  AGAC_MODEL      varsayılan claude-opus-5-5
  AGAC_EFOR       low | medium | high (boşsa modelin varsayılanı)
  AGAC_YEDEK_MODEL  "kapali" yazılırsa sunucu tarafı yedek model (fallback) kapatılır
"""
import base64
import json
import os

from app.providers.base import SEMALAR, GorselSaglayici, SaglayiciHatasi, prompt_oku


class AnthropicSaglayici(GorselSaglayici):
    ad = "anthropic"

    def __init__(self):
        try:
            import anthropic
        except ImportError as e:  # pragma: no cover
            raise SaglayiciHatasi("anthropic paketi kurulu değil: pip install -r requirements.txt") from e
        self._anthropic = anthropic
        self.client = anthropic.Anthropic()
        self.model = os.environ.get("AGAC_MODEL", "claude-opus-5-5")
        self.efor = os.environ.get("AGAC_EFOR", "").strip() or None
        self.yedek_acik = os.environ.get("AGAC_YEDEK_MODEL", "").lower() != "kapali"

    def bilgi(self):
        return {"ad": self.ad, "model": self.model, "efor": self.efor or "varsayılan"}

    def oku(self, gorev, goruntu, medya_turu):
        a = self._anthropic
        output_config = {"format": {"type": "json_schema", "schema": SEMALAR[gorev]}}
        if self.efor:
            output_config["effort"] = self.efor
        istek = dict(
            model=self.model,
            max_tokens=16000,
            output_config=output_config,
            messages=[{
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": medya_turu,
                            "data": base64.standard_b64encode(goruntu).decode("ascii"),
                        },
                    },
                    {"type": "text", "text": prompt_oku(gorev)},
                ],
            }],
        )
        try:
            if self.yedek_acik:
                # Güvenlik sınıflayıcısı isteği reddederse sunucu aynı isteği uygun bir modelde yeniden dener.
                yanit = self.client.beta.messages.create(
                    betas=["server-side-fallback-2026-07-01"], fallbacks="default", **istek
                )
            else:
                yanit = self.client.messages.create(**istek)
        except a.AuthenticationError as e:
            raise SaglayiciHatasi("Kimlik bilgisi geçersiz. ANTHROPIC_API_KEY ya da `ant auth login` ayarını kontrol et.") from e
        except a.RateLimitError as e:
            raise SaglayiciHatasi("İstek sınırına takıldı, biraz sonra tekrar dene.") from e
        except a.BadRequestError as e:
            raise SaglayiciHatasi(f"İstek reddedildi: {e.message}") from e
        except a.APIStatusError as e:
            raise SaglayiciHatasi(f"Model hatası ({e.status_code}).") from e
        except a.APIConnectionError as e:
            raise SaglayiciHatasi("Modele bağlanılamadı; internet bağlantısını kontrol et.") from e

        if yanit.stop_reason == "refusal":
            raise SaglayiciHatasi("Model bu fotoğrafı değerlendirmeyi reddetti.")
        if yanit.stop_reason == "max_tokens":
            raise SaglayiciHatasi("Model yanıtı yarıda kesildi.")
        metin = next((b.text for b in yanit.content if b.type == "text"), None)
        if metin is None:
            raise SaglayiciHatasi("Model metin döndürmedi.")
        return json.loads(metin)
