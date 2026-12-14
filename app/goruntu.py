"""Görüntü biçimini dosyanın ilk baytlarından tanır (uzantıya güvenmez)."""


def medya_turu(veri: bytes) -> str:
    if veri[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if veri[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if veri[:4] == b"RIFF" and veri[8:12] == b"WEBP":
        return "image/webp"
    if veri[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif"
    raise ValueError("Desteklenen biçimler: JPEG, PNG, WEBP, GIF.")
