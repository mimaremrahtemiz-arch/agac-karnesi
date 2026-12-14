"""data/ klasöründeki tabloları okur (tek seferlik, önbellekli)."""
import json
from functools import lru_cache
from pathlib import Path

VERI = Path(__file__).resolve().parent.parent / "data"


@lru_cache
def json_oku(ad: str) -> dict:
    return json.loads((VERI / ad).read_text(encoding="utf-8"))


def kaynaklar(idler) -> list[dict]:
    tum = json_oku("kaynaklar.json")
    return [{"id": i, **tum[i]} for i in idler if i in tum]
