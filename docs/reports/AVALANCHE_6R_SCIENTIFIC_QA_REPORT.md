# AFET360 — AVALANCHE-6R Bilimsel QA Özet Raporu

**Tarih:** 27 Aralık 2026 · **Revizyon:** `av6r.v2` (`av6r.runout_modeling.v2`) · **Önceki Revizyon:** `av6.v1` (korundu)  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` · `MODEL_NOT_TRAINED` · `NOT_MODEL_READY` · `NOT_CALIBRATED`  
**Değişmez Sınırlar:** `forecast_active=false`, `official_avalanche_warning=false`, `official_avalanche_hazard_zone=false`, `validated_runout_prediction=false`, `attribution_claim=false`, `DYNAMIC_SOLVER_NOT_RUN`, `NOT_VALIDATED_NO_OBSERVED_FOOTPRINTS`.

## 1. Yönetici Özeti

AV-6R bilimsel sertleştirme fazı, AV-6 (`av6.v1`) çığ yayılım araştırma motorunda tespit edilen tüm geometrik, sayısal, yönlendirme, koridor, geodezik alan, il kesişimi, AV-5R crosswalk alan muhasebesi ve artifact bütünlüğü eksiklerini gerçek 6 pilot DEM üzerinde `0 B` yeni dış transfer ile yeniden hesaplayarak gidermiştir.

- **Bilimsel Payload SHA-256 (deterministik, zaman damgasız):** `8d870b623875b977b3071380798b8b5428852a26d903af4c2410f4d343b3ef13`
- **Determinizm Round-Trip:** `PASS` (`deterministic_core_sha256 = 32d47079d9b40211b2da3e4766f23cf7e412c2caa16ef38e0a8da6c10cf84623`)
- **Üst Girdi SHA-256 Doğrulaması:** `10/10 PASS` (AV-4R, AV-5R, AV-2R, geoBoundaries ve 6 Copernicus DEM GLO-30 paftası)
- **Kaynak Bütçesi:** Yeni dış transfer `0 B` (`<= 10 MiB`), yeni DEM `0 B`, yeni yerel disk `78,3874 MiB` (`<= 1 GiB`), Peak OS RSS `495,07 MiB` (`<= 2.048 MiB`), süre `150,09 s` (CPU-only, `<= 2` thread).

## 2. Giderilen 7 Temel Bilimsel Kök Neden

1. **Mesafe Ayrımı ve α–β Literatürü:** `along_track_distance_m`, `horizontal_start_to_endpoint_distance_m`, `vertical_drop_m` ve `local_step_distance_m` ayrıştırıldı; Norveç `α = 0,96β - 1,4°` regresyonu doğru kaynak olan **Bakkehøi, Domaas & Lied (1983, Ann. Glaciol. 4:24–29, n=206, R=0,92, SD=2,3°)** çalışmasına bağlandı ve `FOREIGN_REFERENCE_NOT_CALIBRATED_FOR_TURKIYE` korundu.
2. **Sıkı Aşağı Yönlü D8 ve 6 Sonlanma Statüsü:** Gizli `-0,05` yokuş yukarı tırmanma toleransı kaldırıldı (`uphill_tolerance_allowed=false`); 6 ayrı sonlanma statüsü (`TRAVEL_ANGLE_THRESHOLD_REACHED: 376`, `LOCAL_TERRAIN_MINIMUM: 267`, `FLAT_TERRAIN_LIMIT: 0`, `BOUNDARY_CENSORED: 0`, `INSUFFICIENT_TERRAIN_SUPPORT: 0`, `MAX_STEPS_REACHED: 0`) muhasebeleştirildi.
3. **Tarafsız Senaryo Kimlikleri ve Sıfır Gizli Tolerans:** `ANGLE_28_RESEARCH`, `ANGLE_24_RESEARCH`, `ANGLE_20_RESEARCH`, `ANGLE_18_RESEARCH` kimlikleri (`LEGACY_SCENARIO_ID_MAP` ile geriye uyumlu) tanımlandı; gizli `alpha_angle_deg - 2.0` toleransı `0,0°` yapıldı; `0/1/2` piksel koridor duyarlılığı, `0` kopuk hücre ve `0` monotonluk ihlali doğrulandı.
4. **PRA Başlangıç Pikseli ve Çoklu Tohum Duyarlılığı:** `643/643` `HIGHEST_VALID_INTERIOR_PIXEL` (`0` fallback) denetlendi; `single_seed_represents_full_pra_polygon=false` işareti ve `hakkari_cilo` (25 PRA) çoklu tohum duyarlılığı (medyan kot `0,5574×`, sentroid `0,6721×`) üretildi.
5. **Geodezik Alan ve Gerçek 81 İl Kesişimi:** Yönelim-güvenli `compute_geodesic_area_m2` (dış halka / iç delik / çok parçalı poligon) uygulandı; ulusal `unary_union` ve 81 gerçek `geoBoundaries-TUR-ADM1` kesişimiyle 6 atanmış pilot iline ek olarak **3 komşu il taşması (`TR-08` Artvin, `TR-38` Kayseri, `TR-61` Trabzon → toplam 9 il)** tespit edildi.
6. **Tam V2 Artifact Bütünlüğü:** V1 dosyalarına dokunulmadan 40 tam V2 artifact (4 senaryonun tamamı için 24 pilot zarf GeoJSON, 6 güzergâh GeoJSON, 6 tam topoğrafik profil JSON, 4 ulusal birleşim GeoJSON) SHA-256 ve deterministik feature ID'lerle kalıcılaştırıldı.
7. **AV-5R Crosswalk Uzlaştırması:** `232,8546 km²` (AV-5R düzlemsel) vs `233,3564 km²` (kesin WGS84 geodezik, `+0,5018 km²`, `0,0000 km²` PRA çakışması) ve `26` geometrik bağlı hücre vs `6` saatlik seri çıkarılmış hücre (`123,9859 km²` / `379` PRA) kesin olarak ayrıştırıldı.
