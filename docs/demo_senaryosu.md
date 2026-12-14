# Demo Day senaryosu (3 dakika)

Amaç: Jüri bir dakika içinde "yapay zekâ burada ne yapıyor ve doğru olduğunu nereden bileceğim" sorusunun cevabını görsün.

## Akış

| Süre | Ne olur | Hangi ölçüte yarar |
|---|---|---|
| 0:00-0:20 | Problem: "Bozcaada'da arazisi olan bir çiftçi küçük türbin kurmak istiyor. En yakın istasyon 30 km ötede, ölçüm direği bir yıl sürüyor." | Problem, kullanıcı |
| 0:20-0:50 | Telefonla salondaki ya da kapı önündeki bir ağacı çek, "Pusulayı oku"ya bas, karneyi çıkar. Ekranda sınıf, hız aralığı, yön oku, güven. | YZ katkısı |
| 0:50-1:15 | Jüriden birine sor: "Sizce gövde hangi yöne eğik?" Karnede düzelt ve onayla; karne modelsiz yeniden hesaplanıyor. Mesaj: model yalnız görüyor, sayıları kaynaklı tablo veriyor, son söz insanda. | YZ katkısı, güvenilirlik |
| 1:15-1:45 | Önceden çekilmiş aynı yerdeki üç ağaçla "Yer karnesi". Biri budanmış: uygulama onu "uymayan ağaç" diye işaretliyor, güven buna göre değişiyor. | Güvenilirlik |
| 1:45-2:05 | Danışman: amaç "küçük türbin" seçilir, "Danışmana sor". Ekranda notun yanında danışmanın baktığı kaynaklar tek tek görünür (atlas, geçmiş veri, yakın ağaçlar, türbin eşiği) ve "belirsiz olanlar" listesi. Mesaj: ajan araç kullanıyor ama sayı uydurmuyor. | YZ katkısı |
| 2:05-2:20 | Ortak harita: jürinin az önceki ağacı "Haritaya ekle" ile haritaya düşer. | Vizyon |
| (danışman notunun içinde) | Bağımsız sınama: aynı noktanın geçmiş rüzgâr verisi ve rüzgâr atlası değeri karnenin yanında. "Ağaç 6-7 m/s dedi, geçmiş veri 6,4 diyor" gibi tek cümle. (Gerçek değer neyse o söylenir.) | Doğrulanabilirlik |
| 2:20-2:40 | Test seti sonucu: N fotoğrafta uzmanla tam uyum ve ±1 sınıf uyumu, karışıklık tablosu. Ölçülmüş sayı yoksa bu bölüm atlanır. | Sayıya bağlı iddia |
| 2:40-3:00 | Liken: kabuk fotoğrafı, "deneysel" etiketiyle hava temizliği sınıfı. Kapanış: "Her ağaç bir istasyon; fotoğraflar birikince istasyonsuz yerlerin haritası." | Vizyon |

## Önceden hazırlanacaklar

- **Ağaç seçimi:** Aralık'ta yaprak döken ağaçlarda ölçek daha az güvenilir; uygulama bunu zaten güveni düşürerek gösteriyor. Sahne için iğne yapraklı (çam, sedir, servi), açıkta tek duran ve budanmamış bir ağaç seç. Atölye günü Eskişehir kampüsünde bir aday bul ve fotoğrafını önceden dene.
- **Üç ağaçlık yer karnesi:** Aynı yerden üç fotoğraf, biri bilerek budanmış ya da binaya yakın ağaç.
- **Yedek plan:** İnternet ya da model çalışmazsa aynı akışı önceden kaydedilmiş karnelerle göster (JSON dosyaları, `AGAC_SAGLAYICI=mock` değil; mock sonuçlar gerçek gibi sunulmaz). Kısa bir ekran kaydı da al.
- **Sera seçeneği:** Danışmanda amaç "sera" seçilirse not, yerin iklimini FAO ölçütleriyle tablo hâlinde ve uydudan aylık NDVI/NDWI grafiğini de gösterir. Sahnede türbin ya da sera senaryosundan yalnız birini göster; ikisi süreyi aşar. İklim ve uydu kısmını atölyede gerçek veriyle dene; çalışmazsa ekranda "kapalı" ya da "ulaşılamadı" yazar.
- **Harita:** Aynı kampüsteki ağaçlar tek hücrede (yaklaşık 10 km) birleşir, haritada tek daire olur. Haritanın etkileyici görünmesi için farklı yerlerden okumalar gerekir: test setindeki açık lisanslı, koordinatlı fotoğraflar (Bozcaada, Çeşme vb.) okunup haritaya eklenebilir. Uydurma okuma eklenmez.
- **Danışman:** Sahneden önce gerçek modelle en az birkaç kez dene. Model çalışmazsa kurallı yedek aynı ekranı verir ve notta "kurallı (model yok)" yazar; bunu gizleme.
- **Pusula:** Telefonun pusulasını salon içinde metal ve elektronik yanıltabilir. Yön butonları elle seçim için duruyor; sahnede yön sorulursa "kuzey" gibi bilinen bir yönü elle seç.

## Jürinin sorabileceği sorular ve kısa cevaplar

- **"Model sınıfı yanlış okursa?"** Kullanıcı düzeltip onaylıyor; test setinde uyuşma oranını ölçüyoruz; güven düzeyi açıkça gösteriliyor.
- **"Ölçek Türkiye ağaçlarında geçerli mi?"** Ölçek ABD'de iğne yapraklılarla kalibre edildi; bu yüzden geniş yapraklılarda güven düşüyor ve Türkiye için test setiyle yeniden ölçüyoruz.
- **"Neden atlas yetmiyor?"** Atlas bir modeldir, yerel etkiyi kaçırabilir. Ağaç o noktada yıllarca yaşamış bir kayıttır. İkisi birlikte gösteriliyor, biri ötekini sınıyor.
- **"Kişisel veri?"** Fotoğraf saklanmıyor, EXIF siliniyor, konum yaklaşık 10 km'ye yuvarlanıyor.
