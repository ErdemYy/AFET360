# AFET360 — MET-2 Türkiye Tarihsel Şiddetli Hava Olayları Envanteri Raporu

**Tarih:** 2026-12-16 · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` (`MODEL_NOT_TRAINED`, `negative_labels_generated=false`, `confirmed_independent_physical_events=null`)

## 1. Gerçek Olay Düzeyi Envanter Kapsamı ve Dürüstlük İlkesi
- Açık ve yeniden dağıtım izinli bir Türkiye olay-düzeyi tarihsel şiddetli hava kataloğu (hortum, dolu, fırtına, yıldırım vb.) mevcut lisans kapıları (ESSL ESWD `>25` anlaşma şartı, AFAD TABB erişim/lisans engeli, MGM PDF toplu istatistik sınırı, AMS dergi telifi) altında **izinsiz olarak edinilmemiştir**.
- Bu nedenle canlı veritabanı olay tablolarında **0 uydurma olay** bulunur; tüm 11 MET-2 PostGIS tablosu, 13 salt okunur API uç noktası, 8 coğrafi hassasiyet sınıfı, hortum (`F` ≠ `EF`), dolu (`max_hail_diameter_cm=None` ≠ `0`), duplicate uzlaştırma (`auto_merged=false`), etki sözleşmesi (para birimi/fiyat yılı normalizasyonu olmadan toplama yasağı) ve istasyon–olay eşleştirme sözleşmeleri eksiksiz kurulmuştur.

## 2. Kapsam ve Raporlama Yanlılığı (Reporting Bias)
- Nüfus yoğunluğu, 2010 sonrası medya/sosyal medya artışı, kırsal/kentsel fark, radar ve istasyon ağ kapsamı ile kurumsal raporlama metodolojisi değişiklikleri nedeniyle:
  1. Kayıt bulunmayan il veya dönem "olay yaşanmamış bölge" sayılmaz (`absence_of_record_means_zero_events=false`).
  2. Tarihsel rapor sayısındaki artış doğrudan fiziksel meteorolojik artış olarak yorumlanmaz.
  3. Sıfır negatif etiket (`negative_labels_generated=false`) üretilmiştir.
- İstasyon–olay eşleştirmede (`StationEventCollocationContract`) yüksek rüzgâr hortumu kanıtlamaz (`proves_tornado_or_event=false`) ve olay sonrası istasyon ölçümü geçmiş tahmin girdisi olarak kullanılamaz (`usable_as_historical_forecast_feature=false`).
