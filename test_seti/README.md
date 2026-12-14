# Test seti (20 fotoğraf hedefi)

Amaç: modelin Griggs-Putnam sınıfının uzman sınıflamasıyla uyuşma oranını ve sonucun Global Wind Atlas ile tutarlılığını ölçmek.

## Klasör düzeni

```
test_seti/
  etiketler.csv        her fotoğraf için bir satır (aşağıda)
  fotograflar/         fotoğraf dosyaları (JPEG ya da PNG)
  sonuclar/            degerlendir.py çıktıları (ozet_*.json, ayrinti_*.csv)
  ornek_sentetik/      çizilmiş 4 örnek; yalnız akışı denemek için
```

## etiketler.csv sütunları

| Sütun | Açıklama |
|---|---|
| dosya | `fotograflar/` içindeki dosya adı |
| kaynak_url | Fotoğrafın sayfası (ör. Wikimedia Commons dosya sayfası) |
| lisans | CC0, CC BY 4.0, CC BY-SA 4.0, kamu malı... Belirsizse fotoğrafı ekleme. |
| yazar | Atıf için fotoğrafçının adı |
| yer | Ör. Bozcaada, Çeşme |
| enlem, boylam | Ağacın yaklaşık konumu (atlas değerini bulmak için) |
| kamera_yonu_derece | Fotoğraf çekilirken kameranın baktığı yön (0 = kuzey). Bilinmiyorsa boş bırak; yön ölçülmez. |
| uzman_gp_sinifi | 0-7, sen ya da bir uzman tarafından modelden bağımsız verilen sınıf |
| uzman_ruzgar_geldigi_derece | Biliniyorsa hâkim rüzgârın geldiği yön (ör. 22 = kuzey-kuzeydoğu) |
| gwa_hiz_ms | globalwindatlas.info'dan okunan yıllık ortalama hız |
| gwa_yukseklik_m | O değerin yüksekliği (ör. 10) |
| not | Serbest not |

## Fotoğraf toplama kuralları

1. Yalnız lisansı açıkça yazılı fotoğrafları al; yazar, lisans ve adresi CSV'ye yaz. Sunumda atıf ver.
2. Tek başına duran, tamamı kadrajda, mümkünse iğne yapraklı ağaçlar seç. Budanmış şehir ağaçlarını ayrı not et.
3. Sınıf dağılımını karıştır: 0-1, 2-3, 4-5, 6-7 gruplarından birkaçar fotoğraf.
4. Uzman sınıfını modeli çalıştırmadan ÖNCE yaz; sonradan düzeltme.
5. Kamera yönü genelde bilinmez. Kendi çektiğin fotoğraflarda yönü kaydet; yön ölçümü yalnız bu satırlarla yapılır.

## Çalıştırma

```bash
python -m scripts.degerlendir                                  # mock ile akış testi
AGAC_SAGLAYICI=anthropic python -m scripts.degerlendir         # gerçek model (ücretli)
```

Raporlanan ölçüler: tam uyuşma, ±1 sınıf uyuşma, karesel ağırlıklı kappa, yön hatası (45° içinde oranı), atlas değerinin tahmin aralığına düşme oranı ve karışıklık matrisi.
