# AFET360 Deprem Modülü — Mekânsal-Zamansal Kümelendirme Metodolojisi (EQ-5)

**Algoritmalar:** `eq5.dbscan.geodesic.v1`, `eq5.hdbscan.geodesic.v1`, `eq5.st_dbscan.geodesic.v1`  
**Kapsam:** Gerçek tarihsel deprem kataloglarında betimleyici ve keşifsel mekânsal-zamansal küme analizi  
**Bilimsel Sınır:** Kesin deprem tahmini, yaklaşan deprem alarmı, deprem habercisi iddiası, ETAS eğitimi, PSHA veya bina/bölge risk skoru **üretilmez** (`official_warning = false`, `official_early_warning = false`, `causal_attribution = "NOT_ESTABLISHED"`, `as_of_eligible = false`).

---

## 1. Veri Hazırlama ve Jeodezik Uzaklık Metriği

- **Öklid Derece Yasağı:** Enlem ve boylam dereceleri doğrudan Öklid mesafesi olarak kullanılmaz; tüm komşuluk sorguları küresel **Haversine jeodezik mesafesi (`WGS84_HAVERSINE_KM`)** ile yapılır (`pyproj.Geod(ellps="WGS84")` referansıyla `< %0,5` bağıl hata doğrulandı).
- **2B vs 3B Ayrımı:** Eksik (`null`) ve sabitlenmiş (`depth_fixed = true`) derinlikler nedeniyle sahte 3B özellik uydurulmaz; EQ-5 kümelendirmesi açıkça `2D_EPICENTER` modundadır.
- **Deterministik Sıralama & Tekilleştirme:** Tüm giriş olayları `(origin_time UTC, event_id)` sırasına alınır ve mükerrer `event_id` kayıtları engellenir.
- **Bellek Sınırlı Yürütme:** Yoğun $N \times N$ mesafe matrisi oluşturulmaz; DBSCAN ve HDBSCAN için mekânsal hash ızgarası (`_GeodesicSpatialGrid`), ST-DBSCAN için zaman sıralı ikili arama penceresi kullanılır (`< 2 GiB` hedefli, `< 4 GiB` sert RAM sınırı).

---

## 2. Algoritmalar

1. **DBSCAN (`eq5.dbscan.geodesic.v1`):** `spatial_eps_km` ve `min_samples` parametreleriyle `CORE`, `BORDER` ve `NOISE (-1)` ayrımı yapar. Küme kimlikleri yalnızca istatistiksel olay gruplamasıdır; tektonik fay kimliği olarak sunulmaz.
2. **HDBSCAN (`eq5.hdbscan.geodesic.v1`):** Geodezik $k$-NN çekirdek uzaklıkları (`core_distance_km`), seyrek karşılıklı erişilebilirlik grafı, Kruskal/Prim MST, yoğunlaştırılmış ağaç (`min_cluster_size`) ve **Excess of Mass (EOM)** seçimiyle değişken yoğunluklu kümeleri ve `persistence` değerlerini üretir. `membership_strength` yalnızca algoritmik yoğunluk üyelik gücüdür; **kalibre edilmiş deprem olasılığı değildir**.
3. **ST-DBSCAN (`eq5.st_dbscan.geodesic.v1`):** Mekânsal (`spatial_eps_km`) ve zamansal (`temporal_eps_hours`) eşikleri birbirinden kesin olarak ayırır; zaman ile mekân arasında keyfi dönüşüm katsayısı kullanmaz. Aynı episantrda farklı zamanlarda oluşan sekansları ayırabilir.
4. **Küme Kararlılığı:** Parametre (`±%20`), zaman penceresi (`±%25–28`) ve `%85` deterministik alt-örneklem pertürbasyonları etiket permütasyonundan bağımsız **Adjusted Rand Index (ARI)** ve **Adjusted Mutual Information (AMI)** ile ölçülür (`ARI >= 0.75: STABLE`, `0.45–0.75: MODERATE`, `< 0.45: UNSTABLE`).
