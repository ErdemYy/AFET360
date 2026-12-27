# AFET360 — AVALANCHE-7 Veri Kalitesi, Tarihsel Çakıştırma ve Determinizm Raporu

**Tarih:** 27 Aralık 2026 · **Revizyon:** `av7.v1`

## 1. Geometri ve Envanter Kalitesi

- **Karantinaya Alınan Bozuk Geometri:** `0`
- **Hariç Tutulan `building:part`:** `0` (`test_av7_osm_deduplication_building_parts_point_vs_footprint_and_tunnels` ile doğrulandı)
- **Tekilleştirilen Multipolygon Relation Üye Yolu:** **`4`**
- **Nokta vs Poligon Ayrımı:** `4.475` bina footprint + `7` bina noktası; `116` yerleşim noktası + `158` yerleşim poligonu.
- **Yüzey vs Yeraltı Tünel Ayrımı:** `13` yeraltı tünel yolu envanterde ayrıldı (`0,00 m` senaryo kesişimi).
- **OSM Tamlık Sınırlaması:** `hakkari_cilo` (`0` bina) ve `toroslar_aladaglar` (`13` bina) kırsal dağlık alanlarda OSM haritalama eksikliği gösterebilir (Herfort et al., 2023).

## 2. AV-2R Tarihsel Olay Çakıştırması (`RETROSPECTIVE_PRESENT_DAY_EXPOSURE_OVERLAY`)

- **Değerlendirilen Kanonik AV-2R Olayı:** `11` (`0` tanesi `ANGLE_24_RESEARCH` bugünkü zarfı ile noktasal kesişiyor — olaylar yerleşim/il sentroididir).
- **Bilimsel Kısıtlar:** `strict_as_of_eligible = false`, `modern_osm_is_historical_building_stock = false`, `scenario_intersection_equals_historical_impact = false`. Gerçek hasar ve can kaybı yalnızca AV-2R tarihsel kaynak kanıtına bağlıdır.

## 3. Determinizm ve Artifact Provenance

- **`scientific_payload_sha256`:** `c067b87ee4ca2d51e3932756de0ae597e2d7847cc0a6191f64f67e4c4023abf8`
- **`exposure_records_artifact_sha256`:** `39c91e0c554ba3f62e91f14e25dcd9b6ddf7c0b5b2f9d36d92915d3b287eae7c`
- **Determinizm Round-Trip:** İki bağımsız koşturmada `scientific_payload_sha256` bit-birebir eşleşti (**PASS**).
- **Yerel İzole PostGIS Import:** Yerel Docker Desktop daemon kapalı olduğundan yerel izole import `NOT_RUN` (CI PostGIS upgrade/downgrade/recovery kapıları ayrı doğrulanır).
