# Lisanslar

Lisanslar 13 Aralık 2026'da kurulan paketlerin kendi meta verisinden okundu. Sürüm yükseltirsen tekrar kontrol et.

## Kütüphaneler

| Paket | Ne için | Lisans |
|---|---|---|
| FastAPI | Web sunucusu ve API | MIT |
| Starlette (FastAPI ile gelir) | Web çatısı | BSD-3-Clause |
| Uvicorn | Sunucuyu çalıştırma | BSD-3-Clause |
| Pydantic | JSON doğrulama | MIT |
| python-multipart | Fotoğraf yükleme formu | Apache-2.0 |
| anthropic (Anthropic Python SDK) | Claude sağlayıcısı | Apache-2.0 (paket meta verisine göre) |
| httpx | Testler (yalnız geliştirme) | BSD-3-Clause |
| Pillow | Sentetik örnek üretimi (yalnız geliştirme) | MIT-CMU |
| rasterio (isteğe bağlı, kurulu değil) | GWA GeoTIFF okuma | BSD-3-Clause |

Hepsi izin verici (permissive) lisanslardır; ticari kullanıma ve değiştirmeye izin verir, lisans metninin korunmasını ister.

## Veri

| Veri | Lisans ve atıf |
|---|---|
| Leaflet 1.9.4 (harita sayfası, unpkg'den yüklenir) | BSD-2-Clause. |
| OpenStreetMap harita karoları | Veri ODbL; haritada "© OpenStreetMap katkıcıları" yazar. tile.openstreetmap.org yoğun kullanım için değildir; yayına çıkarsa kendi karo sağlayıcısı gerekir. |
| OMAFRA küçük türbin sayfası | Danışmanın türbin eşiği (4,0-4,5 m/s) bu sayfadan alıntılanır; kaynak notta gösterilir. |
| Copernicus Sentinel-2 L2A (Earth Search STAC, Element 84) | Copernicus Sentinel verisi ücretsiz ve açıktır; değiştirilmiş veride "Contains modified Copernicus Sentinel data [yıl]" yazılır (arayüzde yazıyor). Earth Search ücretsiz bir hizmettir, süreklilik garantisi yoktur. Yalnız `AGAC_UYDU=acik` ise kullanılır. |
| rasterio (isteğe bağlı) | BSD-3-Clause. Uydu analizi ve atlas GeoTIFF'i için. |
| FAO (2013) sera iyi tarım uygulamaları | Sera ölçütleri bu yayından alıntılanır, kaynak ekranda gösterilir. |
| Open-Meteo Historical Weather API (ERA5) | Veri CC BY 4.0, atıf: "Weather data by Open-Meteo.com". Ücretsiz API ticari olmayan kullanım içindir; ticari kullanımda ücretli plan gerekir. Yalnız `AGAC_GECMIS=acik` ise kullanılır. |
| Global Wind Atlas 3.0 | CC BY 4.0. Atıf: "Global Wind Atlas 3.0, DTU Wind Energy ve Dünya Bankası Grubu". |
| Griggs-Putnam tablosu | ABD Enerji Bakanlığı için hazırlanmış kamu raporu (PNL-2521 Rev. 1). Sayılar kaynak gösterilerek kullanılıyor. |
| Test seti fotoğrafları | Yalnız lisansı açıkça belirtilmiş fotoğraflar (CC0, CC BY, CC BY-SA, kamu malı). Her fotoğrafın yazarı, lisansı ve adresi `test_seti/etiketler.csv` içinde yazılmalı. Lisansı belli olmayan fotoğraf kullanılmaz. |
| Sentetik örnekler | Bu projede üretildi. |

## Model ve API

Gerçek model kullanıldığında sağlayıcının kullanım koşulları ve kullanım politikası geçerlidir. Fotoğraflar sağlayıcıya gönderilir.
