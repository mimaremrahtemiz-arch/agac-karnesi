"""Test seti değerlendirmesi: modelin Griggs-Putnam sınıfı uzmanla ne kadar uyuşuyor?

Kullanım (proje klasöründen):
  python -m scripts.degerlendir                       # test_seti/etiketler.csv
  python -m scripts.degerlendir --etiketler test_seti/ornek_sentetik/etiketler.csv --klasor test_seti/ornek_sentetik
  AGAC_SAGLAYICI=anthropic python -m scripts.degerlendir

Raporlanan ölçüler:
  - Tam uyuşma oranı: model sınıfı = uzman sınıfı
  - ±1 uyuşma oranı: fark en fazla 1 sınıf (komşu sınıfların hız aralıkları örtüşür)
  - Ağırlıklı kappa (karesel): şans eseri uyuşmayı düşerek sıralı uyumu ölçer
  - Yön: uzmanın rüzgâr yönüyle açı farkı ve 45° içinde kalma oranı
  - Atlas: Global Wind Atlas değerinin modelin hız aralığına düşme oranı
Sonuçlar test_seti/sonuclar/ altına CSV ve JSON olarak yazılır.
"""
import argparse
import csv
import json
import sys
import time
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))

from app.goruntu import medya_turu  # noqa: E402
from app.providers import SaglayiciHatasi, saglayici_al  # noqa: E402
from app.ruzgar.griggs_putnam import hiz_araligi  # noqa: E402
from app.ruzgar.yon import aci_farki, ruzgar_yonu  # noqa: E402
from app.semalar import RuzgarOkuma  # noqa: E402


def sayi(deger):
    try:
        return float(deger) if str(deger).strip() != "" else None
    except ValueError:
        return None


def agirlikli_kappa(ciftler, k=8):
    """Karesel ağırlıklı Cohen kappa (0-7 sıralı sınıflar)."""
    n = len(ciftler)
    if n == 0:
        return None
    gozlenen = [[0] * k for _ in range(k)]
    for a, b in ciftler:
        gozlenen[a][b] += 1
    satir = [sum(r) for r in gozlenen]
    sutun = [sum(gozlenen[i][j] for i in range(k)) for j in range(k)]
    pay = payda = 0.0
    for i in range(k):
        for j in range(k):
            w = ((i - j) ** 2) / ((k - 1) ** 2)
            pay += w * gozlenen[i][j] / n
            payda += w * satir[i] * sutun[j] / (n * n)
    return None if payda == 0 else round(1 - pay / payda, 3)


def main():
    ap = argparse.ArgumentParser(description="Ağaç Karnesi test seti değerlendirmesi")
    ap.add_argument("--etiketler", default=str(KOK / "test_seti" / "etiketler.csv"))
    ap.add_argument("--klasor", default=str(KOK / "test_seti" / "fotograflar"))
    ap.add_argument("--saglayici", default=None, help="mock | anthropic (varsayılan: AGAC_SAGLAYICI)")
    ap.add_argument("--cikti", default=str(KOK / "test_seti" / "sonuclar"))
    a = ap.parse_args()

    saglayici = saglayici_al(a.saglayici)
    if saglayici.ad == "mock":
        print("UYARI: mock sağlayıcı fotoğrafa bakmaz; aşağıdaki sayılar yalnız akışı test eder, doğruluk değildir.\n")

    with open(a.etiketler, encoding="utf-8") as f:
        satirlar = [r for r in csv.DictReader(f) if r.get("dosya", "").strip() and not r["dosya"].startswith("#")]
    if not satirlar:
        print(f"{a.etiketler} içinde etiketli fotoğraf yok. test_seti/README.md'ye bak.")
        return

    ayrinti, siniflar, yon_hatalari, atlas_sonuclari = [], [], [], []
    for r in satirlar:
        yol = Path(a.klasor) / r["dosya"]
        kayit = {"dosya": r["dosya"], "uzman_gp": r.get("uzman_gp_sinifi", "")}
        if not yol.exists():
            kayit["hata"] = "dosya yok"
            ayrinti.append(kayit)
            print(f"- {r['dosya']}: dosya bulunamadı")
            continue
        veri = yol.read_bytes()
        try:
            okuma = RuzgarOkuma.model_validate(saglayici.oku("ruzgar", veri, medya_turu(veri))).model_dump()
        except (SaglayiciHatasi, ValueError) as e:
            kayit["hata"] = str(e)
            ayrinti.append(kayit)
            print(f"- {r['dosya']}: {e}")
            continue
        model_gp = okuma["gp_sinifi"]
        kayit.update(model_gp=model_gp, model_guven=okuma["gorsel_guven"], model_egilme=okuma["egilme_yonu_goruntude"])
        uzman = sayi(r.get("uzman_gp_sinifi"))
        if uzman is not None:
            siniflar.append((int(uzman), model_gp))
            kayit["fark"] = model_gp - int(uzman)

        yon = ruzgar_yonu(okuma["egilme_yonu_goruntude"], sayi(r.get("kamera_yonu_derece")))
        uzman_yon = sayi(r.get("uzman_ruzgar_geldigi_derece"))
        if yon["hesaplandi"]:
            kayit["model_yon"] = yon["ruzgar_geldigi_derece"]
            if uzman_yon is not None:
                hata = aci_farki(yon["ruzgar_geldigi_derece"], uzman_yon)
                yon_hatalari.append(hata)
                kayit["yon_hatasi"] = round(hata, 1)

        gwa = sayi(r.get("gwa_hiz_ms"))
        aralik = hiz_araligi(model_gp)
        if gwa is not None and aralik["alt_ms"] is not None:
            icinde = gwa >= aralik["alt_ms"] and (aralik["ust_ms"] is None or gwa <= aralik["ust_ms"])
            atlas_sonuclari.append(icinde)
            kayit.update(gwa_ms=gwa, aralik=aralik["metin"], atlas_icinde=icinde)
        ayrinti.append(kayit)
        print(f"- {r['dosya']}: uzman {r.get('uzman_gp_sinifi') or '?'}, model {model_gp} ({okuma['gorsel_guven']})")

    n = len(siniflar)
    oran = lambda x, m: None if m == 0 else round(100 * x / m, 1)  # noqa: E731
    ozet = {
        "saglayici": saglayici.bilgi(),
        "tarih": time.strftime("%Y-%m-%d %H:%M"),
        "foto_sayisi": len(satirlar),
        "siniflanan": n,
        "tam_uyusma_yuzde": oran(sum(1 for u, m in siniflar if u == m), n),
        "arti_eksi_1_uyusma_yuzde": oran(sum(1 for u, m in siniflar if abs(u - m) <= 1), n),
        "agirlikli_kappa": agirlikli_kappa(siniflar),
        "yon_karsilastirilan": len(yon_hatalari),
        "yon_ortalama_hata_derece": round(sum(yon_hatalari) / len(yon_hatalari), 1) if yon_hatalari else None,
        "yon_45_derece_icinde_yuzde": oran(sum(1 for h in yon_hatalari if h <= 45), len(yon_hatalari)),
        "atlas_karsilastirilan": len(atlas_sonuclari),
        "atlas_aralik_icinde_yuzde": oran(sum(atlas_sonuclari), len(atlas_sonuclari)),
        "karisiklik_matrisi_uzman_satir_model_sutun": [
            [sum(1 for u, m in siniflar if u == i and m == j) for j in range(8)] for i in range(8)
        ],
    }

    cikti = Path(a.cikti)
    cikti.mkdir(parents=True, exist_ok=True)
    damga = time.strftime("%Y%m%d_%H%M%S")
    alanlar = sorted({k for d in ayrinti for k in d}, key=lambda k: (k != "dosya", k))
    with open(cikti / f"ayrinti_{damga}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=alanlar)
        w.writeheader()
        w.writerows(ayrinti)
    (cikti / f"ozet_{damga}.json").write_text(json.dumps(ozet, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\nÖZET")
    print(f"  Sınıflanan fotoğraf: {n} / {len(satirlar)}")
    print(f"  Tam uyuşma: %{ozet['tam_uyusma_yuzde']}   ±1 sınıf: %{ozet['arti_eksi_1_uyusma_yuzde']}   ağırlıklı kappa: {ozet['agirlikli_kappa']}")
    print(f"  Yön: {len(yon_hatalari)} fotoğraf, ortalama hata {ozet['yon_ortalama_hata_derece']}°, 45° içinde %{ozet['yon_45_derece_icinde_yuzde']}")
    print(f"  Atlas: {len(atlas_sonuclari)} fotoğraf, aralık içinde %{ozet['atlas_aralik_icinde_yuzde']}")
    print(f"  Dosyalar: {cikti}/ozet_{damga}.json, ayrinti_{damga}.csv")


if __name__ == "__main__":
    main()
