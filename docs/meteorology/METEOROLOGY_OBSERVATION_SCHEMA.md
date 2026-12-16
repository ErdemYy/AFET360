# AFET360 — Meteoroloji İstasyon Gözlem Şeması ve Kalite Semantiği (MET-1)

**Migration:** `met_0001_foundation` (`down_revision = 0010_terrain_raster_foundation`) · **Şema:** `meteorology`.

## 1. Gözlem Benzersiz Kimliği ve Gerçek/Sentetik Ayrımı

`meteorology.meteorology_observations` tablosu şu benzersiz anahtarı zorunlu kılar:
`UNIQUE (station_uid, variable_id, observation_time_utc, interval_hours, is_synthetic)`

- `is_synthetic`: Gerçek istasyon gözlemleri (`FALSE`) ile test/fixture kayıtları (`TRUE`) veritabanı düzeyinde ayrılır.
- `interval_hours`: Anlık ölçümler için `-1.0` (sentinel), GHCN-Daily günlük yağış için `24.0`, ISD `AA1` yağış kayıtları için `1.0`, `3.0`, `6.0`, `12.0` veya `24.0` — örtüşen periyotların toplanarak çift sayılmasını engeller.
- `is_trace`: GHCN `M_FLAG='T'` veya ISD `AA1` koşul kodu `2` kayıtlarını gerçek ölçülmüş `0.0 mm`'den ayırır.
- `is_multi_day_accumulation`: GHCN çok günlük birikimleri (`M_FLAG` `A`/`L`) tek güne ait yağış olarak işlenmez (`SUSPECT`, `scientific_eligible=false`).
- `quality_status` (`VALID`, `SUSPECT`, `REJECTED`, `UNASSESSED`): Sağlayıcı kalite bayrağı taşıyan kayıtlar silinmez, karantinaya alınır (`scientific_eligible=false`).
- **Homojenizasyon:** Ham istasyon serilerinde homojenizasyon uygulanmamıştır (`homogenization_applied=false`); uzun dönem trend yorumlarında istasyon taşınma ve cihaz değişikliği etkisi dikkate alınmalıdır.
