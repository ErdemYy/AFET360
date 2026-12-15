

## FL-2C Veri Kökeni (Lineage) Güncellemesi (2026-12-15)
- İşleme revizyonu `FL-2C-v1`: ham edinim dosyaları (`.local/research/flood/fl2/acquisitions/`) değiştirilmeden salt-okunur işlendi.
- CEMS `eventTime`, `activationTime` ve `lastUpdate` ayrı sütunlara ayrıldı (`fl_0004_flood_fl2c_semantics`).
- DFO geniş çokgenleri `COARSE_REGION / COARSE_REGION_POLYGON`, CEMS merkez noktaları `APPROXIMATE_POINT / ACTIVATION_CENTROID` olarak etiketlendi; `assign_nearest_official_basin()` kaldırıldı (`authoritative_official_basins_assigned = 0`).
