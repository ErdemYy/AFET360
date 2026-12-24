# AFET360 — DROUGHT-5 Uydu Bitki Örtüsü Stresi ve Tarımsal Kuraklık API Sözleşmesi

- **Faz:** `DROUGHT-5` (`REVIEW_REQUIRED_WITH_LIMITATIONS`)
- **Önek (Prefix):** `/api/v1/drought/vegetation`
- **Toplam Kuraklık API Uç Noktası:** `104` salt okunur `GET` (`90` mevcut DROUGHT-0..4 + `14` yeni DROUGHT-5; yazma / arka plan indirme yok).
- **Şema Revizyonu:** `dr_0006_vegetation_stress` (`down_revision = dr_0005_soil_moisture_agri`).
- **Değişmez Bilimsel Sınırlar:** `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `official_drought_declaration=false`, `operational_drought_declaration=false`, `official_agricultural_drought_declaration=false`, `crop_yield_prediction_active=false`, `crop_loss_estimation_active=false`, `forecast_active=false`, `attribution_claim=false`, `global_system_baseline_frozen=false`.

## 1. Yeni Salt Okunur GET Uç Noktaları (14 Adet)

| # | Uç Nokta | Amaç | Temel Tablo / Kaynak | Temel Filtreler |
|---|---|---|---|---|
| 1 | `GET /api/v1/drought/vegetation/products` | Uydu ürün kayıt defteri, Earthdata `AUTH_REQUIRED` ve açık COG erişim durumları, yöntem SHA-256 parmak izi | `drought.drought_satellite_products` | — |
| 2 | `GET /api/v1/drought/vegetation/coverage` | 5 bölgeli gerçek MODIS C6.1 pilot kapsamı vs ulusal keşifsel ERA5-Land buharlaşma kesri ayrımı | `drought_satellite_vi_observations`, `drought_satellite_lst_observations` | `include_synthetic` |
| 3 | `GET /api/v1/drought/vegetation/vi-observations` | Native 500m Terra `MOD13A1.061` NDVI & EVI gözlemleri (QA, bulut/kar, negatif NDVI sayacı) | `drought.drought_satellite_vi_observations` | `region_id`, `obs_year`, `obs_month`, `revision_tag`, `include_synthetic`, `limit`, `offset` |
| 4 | `GET /api/v1/drought/vegetation/lst-observations` | Native 1km Terra `MOD11A2.061` Gündüz & Gece LST (`not_equivalent_to_t2m=true`) | `drought.drought_satellite_lst_observations` | `region_id`, `obs_year`, `obs_month`, `revision_tag`, `include_synthetic`, `limit`, `offset` |
| 5 | `GET /api/v1/drought/vegetation/climatology` | Uyduya özgü `2001–2020` referans klimatolojisi (`1991–2020` iklim baseline'ından ayrı) | `drought.drought_vegetation_climatology` | `baseline_id`, `region_id`, `variable_id`, `include_synthetic`, `limit`, `offset` |
| 6 | `GET /api/v1/drought/vegetation/indices` | Birleşik VCI, TCI (Gündüz/Gece), VHI (`alpha=0.5`), NDVI anomali ve yüzdelik | `drought.drought_vegetation_stress_indices` | `baseline_id`, `region_id`, `period_role`, `include_synthetic`, `limit`, `offset` |
| 7 | `GET /api/v1/drought/vegetation/vci` | VCI ham (`vci_raw`) ve sınırlandırılmış (`vci_bounded`) ayrı çıktılar | `drought.drought_vegetation_stress_indices` | `baseline_id`, `region_id`, `include_synthetic`, `limit`, `offset` |
| 8 | `GET /api/v1/drought/vegetation/tci` | Gündüz ve Gece TCI ayrı çıktılar | `drought.drought_vegetation_stress_indices` | `baseline_id`, `region_id`, `include_synthetic`, `limit`, `offset` |
| 9 | `GET /api/v1/drought/vegetation/vhi` | Keşifsel VHI (`alpha=0.5`), eksik bileşende `NULL`, soğuk/enerji-kısıtlı uyarı bayrağı | `drought.drought_vegetation_stress_indices` | `baseline_id`, `region_id`, `include_synthetic`, `limit`, `offset` |
| 10 | `GET /api/v1/drought/vegetation/land-cover` | ESA WorldCover 2021 10m (`CC-BY-4.0`) kesirsel arazi örtüsü (`irrigation_distinction_status=NOT_AVAILABLE_IN_ESA_WORLDCOVER`) | `drought.drought_land_cover_fractions` | `region_id`, `include_synthetic`, `limit`, `offset` |
| 11 | `GET /api/v1/drought/vegetation/evaporative-stress` | Keşifsel `ERA5_LAND_EVAPORATIVE_FRACTION_EXPLORATORY` (`not_standard_alexi_esi=true`) | `drought.drought_evaporative_stress_exploratory` | `spatial_entity_type`, `spatial_entity_id`, `include_synthetic`, `limit`, `offset` |
| 12 | `GET /api/v1/drought/vegetation/episodes` | Araştırma bitki örtüsü stres epizotları ve sansürleme durumu | `drought.drought_vegetation_stress_episodes` | `region_id`, `include_synthetic`, `limit`, `offset` |
| 13 | `GET /api/v1/drought/vegetation/cross-indicator` | Sabit referans gecikmeli SPI/SPEI/SSMI–MODIS çapraz karşılaştırma (`exploratory_only=true`) | `drought.drought_vegetation_cross_indicator` | `region_id`, `driver_indicator`, `include_synthetic`, `limit`, `offset` |
| 14 | `GET /api/v1/drought/vegetation/limitations` | Sınırlılıklar kaydı ve 6 modüllü çapraz afet devir sözleşmeleri | `drought.drought_vegetation_climatology` | — |

## 2. Güvenlik, Boş DB ve Hata Sözleşmeleri

- **Salt okunur zorunluluğu:** Tüm 104 kuraklık uç noktası yalnızca `GET` metodunu destekler.
- **Boş veritabanı dürüstlüğü:** Tablolar boşsa `database_status = "CONNECTED_EMPTY"` ve `items = []` döner; sahte kayıt üretilmez.
- **Veritabanı erişilemezliği:** PostgreSQL bağlantı hatasında `HTTP 503` döner.
- **Sentetik izolasyon:** Varsayılan `include_synthetic = false` ile sentetik test kayıtları araştırma çıktılarına karışmaz.
- **Sayfalama:** `limit` `[1, 200]`, `offset >= 0`; `COUNT(*)` ve sonuç sorgusu birebir aynı `WHERE` koşullarını kullanır.
