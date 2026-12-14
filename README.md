# Ağaç Karnesi

Bir ağacın fotoğrafından o noktanın **yıllık ortalama rüzgâr aralığını ve hâkim rüzgâr yönünü** (Griggs-Putnam ölçeği), kabuk fotoğrafından da **hava temizliği sınıfını** (likenler, ikinci adım) çıkaran prototip.

Görsel dil modeli yalnız gördüğünü yapılandırılmış JSON olarak yazar (sınıf, eğilme yönü, güven). Hız aralığını, pusula yönünü, güven düzeyini ve atlas karşılaştırmasını **kod**, kaynaklı tablolardan hesaplar. Kullanıcı sonucu düzeltip onaylayabilir.

## Hızlı başlangıç (anahtarsız, mock modu)

```bash
cd agac_karnesi
python3 -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8000
```

Tarayıcıda `http://localhost:8000` aç. Üstte "Deneme modu (mock)" yazar: sonuçlar fotoğrafa bakmadan üretilir, yalnız akışı denemek içindir.

Testler ve örnek değerlendirme:

```bash
python -m unittest discover -s tests -t . -v   # 38 test
python -m scripts.sentetik_ornek_uret
python -m scripts.degerlendir --etiketler test_seti/ornek_sentetik/etiketler.csv --klasor test_seti/ornek_sentetik
```

## Gerçek model ile (Claude)

```bash
ant auth login            # ya da: export ANTHROPIC_API_KEY=...
export AGAC_SAGLAYICI=anthropic
uvicorn app.main:app --reload --port 8000
```

- Anahtar yalnız ortam değişkeninden ya da `ant auth login` oturumundan okunur; koda ve dosyaya yazılmaz.
- Varsayılan model `claude-opus-5-5`. `AGAC_MODEL` ve `AGAC_EFOR` (low, medium, high) ile değiştirilebilir. Diğer ayarlar `.env.example` içinde.
- Güvenlik sınıflayıcısı bir isteği reddederse sunucu aynı isteği uygun bir yedek modelde tekrar dener (`AGAC_YEDEK_MODEL=kapali` ile kapatılır).
- Her fotoğraf bir model çağrısıdır ve API kullanımı ücretlidir.

## Demo adımları (5 dakika)

1. Sunucuyu başlat (yukarıdaki gibi) ve telefonda ya da bilgisayarda aç.
2. Ağacın fotoğrafını seç, "Pusulayı oku"ya bas ya da 8 yön düğmesinden birini seç, istersen konumu ekle.
3. "Karneyi çıkar": sınıf, hız aralığı, yön oku ve güven görünür.
4. "Kontrol et ve onayla" bölümünde sınıfı değiştir ve onayla; karne modelsiz yeniden hesaplanır, "model → sen" farkı görünür.
5. "Bu ağacı ekle" ile aynı yerden 2-3 ağaç daha ekle; yer karnesi ve uymayan ağaç görünür.
6. Danışmanda amacı seç (küçük türbin, sera, bahçe) ve "Danışmana sor": not ve danışmanın baktığı kaynaklar görünür.
7. Konum eklendiyse "Haritaya ekle", sonra "Haritayı aç" (`/harita`).

Sahne akışı ve jürinin olası soruları: `docs/demo_senaryosu.md`.

## Telefonda denemek

Bilgisayar ve telefon aynı ağdaysa `uvicorn app.main:app --host 0.0.0.0 --port 8000` ile başlat, telefondan `http://BILGISAYAR_IP:8000` aç. Tarayıcılar pusulayı yalnız HTTPS ya da localhost üzerinde verir; HTTP'de yönü elle gir ya da 8 yön düğmesini kullan.

## Nasıl çalışır

1. **Fotoğraf:** Tarayıcı fotoğrafı 1568 piksele küçültüp JPEG olarak yeniden kodlar. Bu, EXIF ve GPS etiketlerini siler.
2. **Okuma:** `app/providers/` içindeki sağlayıcı `app/prompts/ruzgar.md` talimatı ve `app/semalar.py` şemasıyla modeli çağırır.
3. **Hesap:** `app/ruzgar/griggs_putnam.py` sınıfı hız aralığına çevirir, `app/ruzgar/yon.py` eğilme yönü + telefon yönünden rüzgârın geldiği yönü bulur (ör. "batıdan, Günbatısı").
4. **Güven:** Modelin görsel güveni, geniş yapraklı ağaçta bir kademe, budanmış ağaçta en alta düşürülür.
5. **Atlas:** `app/ruzgar/atlas.py`, `data/gwa_noktalar.csv` içinde 5 km yakında bir Global Wind Atlas değeri varsa aralıkla karşılaştırır.
6. **Liken (ikinci adım):** `app/liken/hava.py` büyüme formu ve kaplamadan A-D sınıfı verir. Kurallar kalibre edilmedi; arayüzde "deneysel" yazar.
7. **İnsan onayı:** "Kontrol et ve onayla" bölümünde sınıf, yön ve ağaç türü düzeltilir; `/api/hesapla` modeli çağırmadan yeniden hesaplar.
8. **Yer karnesi:** Aynı yerdeki ağaçlar "Bu ağacı ekle" ile toplanır; `app/birlesik.py` hız aralıklarını kesiştirir, yönlerin güvenle ağırlıklı dairesel ortalamasını alır, 90°'den fazla sapan ağacı "uymayan" diye işaretler. Üç ve daha çok tutarlı ağaç güveni bir kademe artırır; örtüşmeyen aralık ya da dağınık yön düşürür.
9. **Geçmiş rüzgâr verisiyle karşılaştırma (isteğe bağlı, denenmedi):** `AGAC_GECMIS=acik` ise `app/dogrulama/ruzgar_gecmisi.py` Open-Meteo'dan (ERA5) son 3 yılın saatlik 10 m rüzgârını çeker, ortalama hızı ve hâkim yönü karneyle karşılaştırır. Konum 0,1°'ye yuvarlanarak gönderilir, anahtar gerekmez. Bu kod canlı servise karşı denenmedi; ilk sonucu elle kontrol et. ERA5 yaklaşık 25 km (0,25°) çözünürlüklüdür ve 10 m içindir; sonuç doğrulama değil, bağımsız bir karşılaştırmadır.
10. **Danışman (araç kullanan ajan):** "Danışmana sor" kullanıcının amacını (küçük türbin, sera, bahçe, genel) alır. `app/danisman.py` atlas, geçmiş rüzgâr verisi, haritadaki yakın ağaçlar ve amaç eşiği araçlarını çağırır, sonunda yapılandırılmış bir karar notu yazar. `AGAC_SAGLAYICI=anthropic` ise hangi araca bakacağına Claude karar verir (gerçek modelle denenmedi). Diğer durumda aynı araçları sabit sırayla çağıran kurallı yedek çalışır ve notta "kurallı (model yok)" yazar. Arayüz hangi araca bakıldığını ve ne döndüğünü gösterir.
11. **Ortak harita:** "Haritaya ekle" yalnız 0,1°'lik hücre koordinatını, sınıfı, yönü ve güveni `data/harita_okumalar.jsonl` dosyasına yazar (fotoğraf yok). `/harita` sayfası her hücrenin birleşik karnesini Leaflet ve OpenStreetMap üzerinde daire ve rüzgâr çizgisiyle gösterir. Harita sayfası internetten Leaflet ve harita karolarını yükler.
12. **Sera ve bahçe için iklim ve uydu (isteğe bağlı, denenmedi):** Danışmanın iki aracı daha var. `app/dogrulama/iklim.py` son 3 yılın günlük ERA5 verisinden yağış, su ihtiyacı göstergesi (ET0), don günü, en soğuk ay, kış ışınımı, güneşlenme ve en kuvvetli hamleyi çıkarır; ışık ve sıcaklığı FAO (2013) sera yeri ölçütleriyle karşılaştırır (`AGAC_GECMIS=acik`). `app/dogrulama/uydu.py` son 12 ayın bulutsuz Sentinel-2 görüntülerinden noktadaki aylık NDVI ve NDWI'yi hesaplar (`AGAC_UYDU=acik` ve `pip install rasterio`). İkisi de bu ortamda canlı denenmedi; hesaplamaları birim testlerinden geçti. Ağacın rüzgâr okuması ana kaynak olarak kalır; bunlar onu tamamlar.

## Klasörler

| Yol | İçerik |
|---|---|
| `app/main.py` | Web sunucusu ve API (`/api/karne`, `/api/hesapla`, `/api/birlestir`, `/api/danisman`, `/api/harita`, `/harita`, `/api/saglik`, `/api/olcek`) |
| `app/birlesik.py` | Birden çok ağaçtan yer karnesi |
| `app/dogrulama/` | Geçmiş rüzgâr, iklim (sera ölçütleri) ve uydu (NDVI, NDWI) |
| `app/danisman.py` | Araç kullanan danışman ve kurallı yedeği |
| `app/harita.py` | Ortak harita kayıtları ve hücre karneleri |
| `app/providers/` | Sağlayıcı arayüzü (`base.py`), `mock.py`, `anthropic_saglayici.py` |
| `app/prompts/` | Rüzgâr ve liken talimatları |
| `app/semalar.py` | JSON şemaları ve doğrulama modelleri |
| `app/ruzgar/`, `app/liken/` | Hesap modülleri |
| `data/` | Griggs-Putnam tablosu, kaynaklar, liken kuralları, atlas noktaları |
| `static/` | Mobil arayüz (düz HTML, CSS, JS) |
| `test_seti/` | Test seti düzeni ve sonuçlar |
| `scripts/` | Değerlendirme ve sentetik örnek üretimi |
| `docs/` | Demo Day senaryosu (`demo_senaryosu.md`) |

## Yeni sağlayıcı eklemek

`app/providers/base.py` içindeki `GorselSaglayici` sınıfından türet, `oku(gorev, goruntu, medya_turu)` metodunu yaz ve `app/providers/__init__.py` içindeki `SAGLAYICILAR` sözlüğüne ekle. `AGAC_SAGLAYICI=yeni_ad` ile seçilir.

## Bilimsel dayanak ve sınırlar

- Hız aralıkları: Wegley ve ark. (1980), *A Siting Handbook for Small Wind Energy Conversion Systems*, PNL-2521 Rev. 1, Tablo 8 (mph'den m/s'ye çevrildi). Kaynaklar `data/kaynaklar.json` içinde ve her karnede gösterilir.
- Sınıf 0 ve 7 için kaynakta sayısal aralık yok; karne bunu açıkça söyler.
- Ölçek en çok iğne yapraklı, tek başına duran, budanmamış ağaçlarda geçerlidir. Sonuç bir aralıktır; komşu sınıfların aralıkları örtüşür.
- Liken sınıfları yalnız yön göstericidir, ölçülmüş hava kalitesi değildir.

## Gizlilik

- Fotoğraflar sunucuda saklanmaz, yalnız istek süresince bellekte tutulur.
- Konum isteğe bağlıdır; yalnız atlas karşılaştırması için kullanılır, karnede 0,1 dereceye (yaklaşık 10 km) yuvarlanır.
- Kişi bilgisi istenmez ve tutulmaz. Gerçek model kullanıldığında fotoğraf, seçilen sağlayıcıya gönderilir; sağlayıcının kullanım koşulları geçerlidir.

## Lisanslar

Kullanılan kütüphaneler ve verilerin lisansları `LISANSLAR.md` dosyasında.
