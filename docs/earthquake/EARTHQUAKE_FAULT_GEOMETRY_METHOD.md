# AFET360 Deprem Modülü — Aktif Fay Geometrisi ve Jeodezik Yakınlık Metodolojisi (EQ-3)

**Geometri Yöntemi:** `eq3.fault_geometry.v1` · **Yakınlık Yöntemi:** `eq3.fault_proximity.geodesic.v1`  
**Dış Tampon Politikası:** `eq3.outer_buffer.v1` (`0.5°`, `outer_buffer_is_new_aoi = false`)

---

## 1. Koordinat Referans Sistemi (CRS) ve Projeksiyon Politikası

- Ege Bölgesi araştırma alanı (`eq-aoi-aegean-v1`: `25.0–31.5°E, 35.0–40.5°N`) iki UTM zonuna (`EPSG:32635` ve `EPSG:32636`) yayılır.
- Bu nedenle tüm Ege için tek bir düzlemsel UTM zonu **kullanılmaz**.
- Tüm fay geometrileri `EPSG:4326` (WGS84 coğrafi enlem/boylam) olarak saklanır; uzunluk ve nokta-doğru yakınlık hesapları **WGS84 elipsoidi üzerinde gerçek jeodezik (`pyproj.Geod(ellps="WGS84")` ve PostGIS `::geography`)** olarak yapılır.

---

## 2. Geometri Doğrulama, Değişmez Ham Saklama ve Kırpma Ayrımı

1. **Desteklenen Tipler:** Yalnızca `LineString` ve `MultiLineString` (PostGIS depolama tekdüzeliği için `MultiLineString` olarak kanonikleştirilir). `Point`, `Polygon`, boş geometriler, `NaN`/`Inf` koordinatlar, WGS84 dışı koordinatlar (`lon ∉ [-180, 180]`, `lat ∉ [-90, 90]`) ve sıfır uzunluklu çizgiler reddedilir (`invalid_features_rejected`).
2. **Onarım İzlenebilirliği:** `shapely.is_valid == False` durumunda kontrollü `shapely.make_valid` uygulanırsa `was_repaired = true`, `validation_status = "REPAIRED_VALID"` ve `repair_reason` açıkça kaydedilir; onarılamayan geometri reddedilir.
3. **Çift Kayıt (Duplicate) Denetimi:** Aynı `raw_geometry_sha256` özetine sahip tekrarlı geometriler silinmez, `is_duplicate_flagged = true` ile işaretlenir.
4. **Ham vs. Türetilmiş Ayrımı:**
   - `raw_geometry` (`RAW_IMMUTABLE` revizyonu): Orijinal fay izini kırpmadan, SHA-256 özetiyle birlikte değişmez olarak saklar.
   - `derived_clipped_geometry` (`DERIVED_AOI_CLIPPED` revizyonu): Yalnızca görselleştirme ve sınırlı GeoJSON sunumu için tamponlu alan sınırına kırpılmış türev geometridir; ayrı revizyon kaydıyla saklanır.
5. **Eksik Öznitelikler:** GEM GAF-DB'nin `(most_likely, min, max)` belirsizlik demetleri (ör. `(14.0,,)`) eksik alt/üst sınırlar `None` olarak korunacak şekilde ayrıştırılır; hiçbir eksik öznitelik `0` veya `false` olarak uydurulmaz.

---

## 3. Dış Tampon Politikası (`eq3.outer_buffer.v1`) ve Sınır Etkisi (Edge Effect)

- Onaylı araştırma AOI'si `eq-aoi-aegean-v1` (`25.0–31.5°E, 35.0–40.5°N`) **değiştirilmez**.
- AOI sınırına yakın depremlerin hemen dışarıdaki aktif fayları kaçırmaması için yalnızca fay alımında **`+0.5°` dış tampon** (`24.5–32.0°E, 34.5–41.0°N`, enlemine göre ~44–56 km) uygulanır.
- Bu tampon **yeni bir AOI değildir** (`outer_buffer_is_new_aoi = false`).
- Her yakınlık hesabında olayın tamponlu kapsama sınırına olan en kısa jeodezik uzaklığı (`distance_to_coverage_boundary_km`) hesaplanır:
  - Olay kapsama dışındaysa veya veri setinde fay yoksa → **`INSUFFICIENT_FAULT_COVERAGE`** (`distance_m = None`, mesafe uydurulmaz).
  - En yakın haritalanmış fay uzaklığı > sınır uzaklığı ise → **`BOUNDARY_LIMITED`** (kapsama dışındaki haritalanmamış bir fay daha yakın olabilir uyarısı).
  - Aksi halde → **`OK`**.

---

## 4. Gerçek Nokta-Doğru (Point-to-Line) WGS84 Jeodezik Yakınlık Algoritması

- **Köşe (Vertex-Only) Kestirimi Yasaktır:** Sadece fay çizgisinin köşe noktalarına uzaklık ölçülmez; uzun düz fay segmentlerinin orta noktasına yakın depremlerde bu yöntem onlarca km hata üretir.
- **Yöntem:**
  - Çevrimdışı/Python motorunda (`FaultProximityIndex`): Önce muhafazakâr bbox + yerel kosinüs-ölçekli alt sınırla aday segmentler daraltılır; ardından her aday jeodezik kenar $A \to B$ boyunca `pyproj.Geod(ellps="WGS84")` üzerinde **altın oran araması (golden-section search)** ile en yakın nokta $(\lambda^*, \phi^*)$ ve gerçek elipsoidal uzaklık $d$ (metre ve km) `< 1 m` hassasiyetle hesaplanır.
  - Veritabanı üstü anlık API sorgusunda (`/canonical-events/{id}/fault-proximity`): PostGIS `ST_Distance(raw_geometry::geography, point::geography)` ve GiST KNN indeksi kullanılır.
- **Bilimsel Sınırlar:**
  - Hesaplanan mesafe yalnızca **2B yatay yüzey uzaklığıdır** (`is_3d_fault_plane_distance = false`); fay eğimi (dip), derinliği ve 3B kırılma düzlemi mesafesi değildir.
  - Yakınlık sonucu **nedensel fay ilişkilendirmesi değildir** (`fault_association_confirmed = false`, `causal_attribution = "NOT_ESTABLISHED"`).
  - Resmî uyarı, erken uyarı veya tehlike/risk skoru değildir (`official_warning = false`, `official_early_warning = false`, `as_of_eligible = false`).
