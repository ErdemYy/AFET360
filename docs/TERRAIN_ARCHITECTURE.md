# Phase 3C topografik veri ve raster mimarisi

Phase 3C backend altyapısı, Muğla araştırma AOI v1 (`TR-48`, `EPSG:32635`) için kontrollü Copernicus DEM GLO-30 edinimi, bilimsel raster türetimi, 10 km ve 5 km grid topografik özetleri ile salt okunur Terrain API'sini kurar. Mevcut bilimsel şema (`science.data_sources`, `source_datasets`, `source_revisions`, `provenance_records`, `spatial_regions`, `grid_manifests`, `grid_cell_metrics`) korunur ve `0010_terrain_raster_foundation` migration'ı ile eklemeli olarak genişletilir.

```mermaid
flowchart LR
    S3["Copernicus DEM GLO-30 Public\n(AWS Open Data HTTPS)"] --> DL["Streaming Downloader\n(TLS, allowlist, SHA-256)"]
    DL --> RAW[".local/terrain/raw/\n(6 immutable 1x1 deg COGs)"]
    RAW --> PROC["Mosaic + EPSG:32635 30 m\nHorn Slope/Aspect/Hillshade"]
    PROC --> COG[".local/terrain/processed/mugla-v1/\n(4 validated COGs)"]
    COG --> ZONAL["Zonal Grid Stats\n(229 x 10 km + 813 x 5 km)"]
    ZONAL --> DB[("PostgreSQL / PostGIS\nmetadata + 1.042 summaries")]
    COG --> API["FastAPI /api/v1/terrain/*\n(read-only + safe point sample)"]
    DB --> API
```

## Temel tasarım sınırları

- **Veritabanı vs. dosya deposu:** Ham DEM paftaları ve türetilmiş COG dosyaları yerel `.local/terrain/` altında tutulur; PostgreSQL `bytea` içine gömülmez, Git ve Graphify kapsamına alınmaz. Veritabanı yalnızca değişmez metadata, SHA-256 checksum, göreli `object_ref` ve 1.042 hücrelik topografik özetleri saklar.
- **Bilimsel sınırlar:** Copernicus DEM GLO-30 bir **DSM** (Digital Surface Model) ürünüdür; bitki örtüsü ve yapıları içerir, çıplak arazi DTM'si değildir. Topografik özellikler gelecekteki araştırma modelleri için yalnızca girdi niteliğindedir; afet tahmini veya risk skoru üretmez.
- **Otomasyon ve güvenlik:** Otomatik dış veri toplama kapalıdır (`DISABLED`). API üzerinden raster yazma veya indirme başlatılamaz. `afet360_app` yeni tablolarda yalnız `SELECT` yetkisine sahiptir.

[DEM kaynak politikası](DEM_SOURCE_POLICY.md) · [Raster işleme](RASTER_PROCESSING_SPEC.md) · [Terrain API](TERRAIN_API.md) · [Codex frontend handoff](TERRAIN_FRONTEND_HANDOFF.md)
