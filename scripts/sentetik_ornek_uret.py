"""Akışı denemek için 4 basit, çizilmiş ağaç görüntüsü üretir (test_seti/ornek_sentetik/).

Bunlar gerçek fotoğraf değildir ve doğruluk ölçmek için KULLANILMAZ; yalnız arayüzü,
API'yi ve değerlendirme betiğini anahtarsız ve internetsiz denemek içindir.
Gerektirir: Pillow (MIT-CMU lisanslı) -> pip install pillow
Kullanım: python -m scripts.sentetik_ornek_uret
"""
import csv
from pathlib import Path

from PIL import Image, ImageDraw

KOK = Path(__file__).resolve().parent.parent
HEDEF = KOK / "test_seti" / "ornek_sentetik"

# (dosya, sınıf, eğilme: +1 sağa / -1 sola / 0 yok)
ORNEKLER = [("sentetik_gp0.png", 0, 0), ("sentetik_gp2.png", 2, 1), ("sentetik_gp4.png", 4, -1), ("sentetik_gp6.png", 6, 1)]


def ciz(sinif: int, yon: int) -> Image.Image:
    g = Image.new("RGB", (640, 480), (205, 225, 240))
    d = ImageDraw.Draw(g)
    d.rectangle([0, 400, 640, 480], fill=(120, 150, 90))
    egim = yon * sinif * 14            # gövdenin tepe kayması (piksel)
    taban, tepe = (320, 400), (320 + egim, 170)
    d.line([taban, tepe], fill=(90, 60, 35), width=14)
    for i in range(6):                  # dallar: rüzgâr üstü taraf sınıf arttıkça kısalır
        y = 200 + i * 30
        x = 320 + egim * (400 - y) / 230
        alt = 70 + i * 6
        ust = max(8, alt - sinif * 12)
        sag, sol = (alt, ust) if yon >= 0 else (ust, alt)
        if yon == 0:
            sag = sol = alt
        d.line([(x, y), (x + sag, y + 12)], fill=(40, 100, 50), width=10)
        d.line([(x, y), (x - sol, y + 12)], fill=(40, 100, 50), width=10)
    return g


def main():
    HEDEF.mkdir(parents=True, exist_ok=True)
    with open(HEDEF / "etiketler.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["dosya", "kaynak_url", "lisans", "yazar", "yer", "enlem", "boylam", "kamera_yonu_derece",
                    "uzman_gp_sinifi", "uzman_ruzgar_geldigi_derece", "gwa_hiz_ms", "gwa_yukseklik_m", "not"])
        for dosya, sinif, yon in ORNEKLER:
            ciz(sinif, yon).save(HEDEF / dosya)
            # Kamera kuzeye (0°) bakıyor; tepe sağa (doğuya) uzanıyorsa rüzgâr batıdan (270°) gelir.
            gelis = "" if yon == 0 else (270 if yon > 0 else 90)
            w.writerow([dosya, "", "sentetik, bu projede üretildi", "Ağaç Karnesi", "", "", "", 0,
                        sinif, gelis, "", "", "Çizim; doğruluk ölçümü için kullanılmaz"])
    print(f"{len(ORNEKLER)} sentetik görüntü yazıldı: {HEDEF}")


if __name__ == "__main__":
    main()
