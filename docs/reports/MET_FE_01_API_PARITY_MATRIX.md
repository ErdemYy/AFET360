# MET-FE-01 OpenAPI parite matrisi

Canlı `http://127.0.0.1:8437/openapi.json` çıktısından 140 GET doğrulandı. Aşağıdaki yollar `/api/v1/meteorology/` önekiyle çağrılır. Tarayıcı proxy’si aynı yolu `/api/meteorology/` altında kullanır. Path parametreleri rota şablonunda gösterilir. Sorgu türü, enum, sınır ve varsayılanları frontend sözleşme JSON’unda kayıtlıdır. OpenAPI’de adı olmayan yanıtlar `object` ve alan düzeyi açık sözleşmedir.

## Ekran ve bilimsel sınır

| Ekran | Kullanılan API yolları | Özel sınır |
| --- | --- | --- |
| `/meteorology` | `/geography/overview`, `/stations/statistics`, `/events/statistics`, `/sources`, `/climatology/overview`, `/forecast-status`, `/model-status`, `/scientific-readiness`, `/taxonomy`, `/geography/provinces`, `/geography/provinces/{province_id}/geometry` | İl referansı ve meteorolojik kapsam ayrı |
| `/meteorology/stations` | `/stations/statistics`, `/observations/coverage`, `/data-quality`, `/geography/provinces`, `/geography/provinces/{province_id}/geometry`, `/stations`, `/stations/{station_id}`, `/stations/{station_id}/observations`, `/stations/{station_id}/coverage` | Metadata, gözlem kapsamı ve alias muhasebesi ayrı |
| `/meteorology/climatology` | `/climatology/overview`, `/climatology/baselines`, `/climatology/definitions`, `/climatology/assets`, `/climatology/stations`, `/grids`, `/grids/crosswalk`, `/extremes/indices`, `/extremes/annual`, `/extremes/seasonal`, `/climatology/coverage`, `/climatology/quality`, `/climatology/assets/{asset_id}` | Baseline donmadı, raster metadata |
| `/meteorology/temperature` | `/temperature/overview`, `/temperature/heatwaves`, `/temperature/cold-waves`, `/temperature/compound-heat`, `/temperature/tropical-nights`, `/temperature/frost`, `/temperature/definitions`, `/temperature/stations`, `/extremes/annual`, `/temperature/quality`, `/temperature/episodes/{episode_id}` | Sansür, kesinti ve yöntem alanları korunur |
| `/meteorology/precipitation-wind` | `/precipitation/overview`, `/precipitation/extremes`, `/precipitation/windows`, `/precipitation/episodes`, `/precipitation/definitions`, `/wind/extremes`, `/wind/gusts`, `/wind/direction`, `/analysis/compound-weather`, `/analysis/extreme-value-readiness`, `/analysis/precipitation-wind-quality` | Rx1day/Rx5day eksik pencere ve ISD birikim sınırlaması |
| `/meteorology/convective` | `/convection/overview`, `/convection/cases`, `/convection/profiles`, `/convection/instability`, `/convection/wind-shear`, `/convection/helicity`, `/convection/freezing-level`, `/convection/tornado-readiness`, `/convection/hail-readiness`, `/convection/lightning`, `/convection/quality`, `/convection/profiles/{profile_id}`, `/convection/cases/{case_id}` | Gerçek AGL, proxy, parsel ve profil ayrımı |
| `/meteorology/winter-hazards` | `/winter/overview`, `/winter/snowfall`, `/winter/snow-depth`, `/winter/snow-episodes`, `/winter/blizzard`, `/winter/freezing-rain`, `/winter/precipitation-phase`, `/atmosphere/fog`, `/atmosphere/visibility`, `/convection/freezing-level`, `/winter/avalanche-readiness`, `/winter/quality` | SNWD, yağış, SWE ve görüş ayrı |
| `/meteorology/dust` | `/atmosphere/dust`, `/atmosphere/dust/cases`, `/atmosphere/present-weather`, `/atmosphere/visibility`, `/sources`, `/winter/coverage` | CAMS metadata ve mineral toz ayrımı |
| `/meteorology/forecasts` | `/forecasts/overview`, `/forecasts/models`, `/forecasts/runs`, `/forecasts/deterministic`, `/forecasts/ensemble/members`, `/forecasts/ensemble/statistics`, `/forecasts/ensemble/exceedance`, `/forecasts/strict-as-of`, `/forecasts/availability`, `/forecasts/assets`, `/forecasts/readiness`, `/forecasts/runs/{run_id}` | Tarihsel arşiv, ham oran, Strict As-Of |
| `/meteorology/verification` | `/verification/overview`, `/verification/studies`, `/verification/pairs`, `/verification/deterministic`, `/verification/categorical`, `/verification/baselines`, `/verification/coverage`, `/verification/quality`, `/verification/studies/{study_id}` | Tarihsel eşleşme, sıfır payda NULL |
| `/meteorology/ensemble-skill` | `/verification/ensemble`, `/verification/crps`, `/verification/brier`, `/verification/reliability`, `/verification/rank-histogram`, `/verification/spread-skill`, `/verification/limitations` | Küçük örneklem, FSS desteği ve kalibrasyon sınırı |
| `/meteorology/readiness` | `/scientific-readiness`, `/sources`, `/events`, `/inventory`, `/aggregate-statistics`, `/data-quality`, `/verification/calibration-readiness`, `/model-status`, `/verification/limitations`, `/events/{event_id}/sources` | Kanonik olay, toplu sayım ve kaynak sicili ayrı |

Her ekranda DB bağımlı endpoint erişilebilir ve boşsa gelen `CONNECTED_EMPTY` korunur. HTTP 503 veya timeout yeniden deneme sunar. NULL ölçüm sıfıra çevrilmez. Kayıt bulunamayan tekil ayrıntı 404 olabilir. Listelerde varsa `limit`, `offset`, `next_offset` kullanılır. Belgelenmiş toplam kayıt, bazı erken rotalarda sınırlı `next_offset` üretiminin tamamlayıcısıdır.

## Önceki handoff’taki bire bir uyuşmayan yollar

`/climatology/era5-status`, `/convective/freezing-level`, `/convective/overview`, `/convective/profiles`, `/convective/shear`, `/convective/srh`, `/dust/limitations`, `/dust/observations`, `/dust/overview`, `/dust/sources`, `/forecasts/ensemble`, `/forecasts/exceedance`, `/overview`, `/stations/quality`, `/temperature/coldwaves`, `/temperature/extremes`, `/winter/fog`, `/winter/snow`

İstasyon şablonu `{station_id}` ve kimlik örüntüsü `ghcn:...` / `isd:...`. Proxy kimliği URL bileşeni olarak kodlar. Klimatoloji edinimi `climatology/assets`, konveksiyon öneki `convection`, sis ve toz öneki `atmosphere`, ensemble ayrıntıları `forecasts/ensemble/*`. Boş iklim ve doğrulama sonuçlarına saha veya tablo verisi eklenmedi.

## Backend devrine açık maddeler

- 140 şemanın bir bölümü açık nesne veya genel satır zarfı. Alan düzeyinde nullable, birim ve revision bilgisi, 503 gövdesi ve tekil vaka/varlık/profil bağlantıları şemaya eklenebilir.
- İstasyon alternatif kimliklerine ilişkin ayrıntı ve rastgele viewport içinde ölçüm kapsayan istasyon araması ayrı sözleşme ister. İstasyon metadata satırları ölçüm varlığını kanıtlamaz.
- Rüzgâr yönü uç noktası dairesel özet döndürür. Hız ve yön dilimi dağılımı için uygun örneklem veya histogram gerekir. Rüzgâr gülü çizilmedi.
- Ensemble istatistiklerinde çalışma, değişken ve vade alanları var. Sayfa bazlı P10–P90 aralıkları ve P50 gösterilir. Tam fan zaman serisi için aynı örneklem ve grid desteğini garanti eden bütünleşik sorgu açık.
- Profil seviyelerine kararlılık kaydındaki profil kimliğiyle erişilir. Canlı U/V, gerçek istasyon gözlemleri, tüm 81 il geometrisi ve vaka ilişkileri dolu PostGIS ile sınanmadı.
- Bootstrap güven aralıklarının türetilmiş depolama ve API alanı görünürlüğü doğrulanmadı. FSS için yeterli mekânsal gözlem desteği, tarihsel kaynak lisansları ve CAMS erişimi backend sınırıdır.

## OpenAPI envanteri

| Salt okunur GET | Sorgu alanları | Yanıt | Sayfalama sözleşmesi |
| --- | --- | --- | --- |
| `/capabilities` | — | `MeteorologyCapabilitiesResponse` | — |
| `/taxonomy` | — | `TaxonomyResponse` | — |
| `/sources` | `origin`, `eligible_only` | `SourcesResponse` | — |
| `/variables` | `vertical_level` | `VariablesResponse` | — |
| `/scientific-readiness` | — | `ScientificReadinessResponse` | — |
| `/geography/overview` | — | `NationalGeographyOverview` | — |
| `/climatology/definitions` | — | `ClimatologyDefinitionsResponse` | — |
| `/forecast-status` | — | `ForecastStatusResponse` | — |
| `/model-status` | — | `ModelStatusResponse` | — |
| `/geography/provinces` | `region`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/geography/provinces/{province_id}` | — | `object` | — |
| `/geography/provinces/{province_id}/geometry` | — | `object` | — |
| `/geography/coverage` | — | `object` | — |
| `/grids` | `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/grids/{grid_id}/cells` | `bbox`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/grids/crosswalk` | `source_grid_id`, `target_type`, `target_id`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/stations/statistics` | — | `object` | — |
| `/stations` | `province_id`, `source_dataset_id`, `bbox`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/stations/{station_id}` | — | `object` | — |
| `/stations/{station_id}/coverage` | — | `object` | — |
| `/stations/{station_id}/observations` | `variable_id`, `start`, `end`, `include_synthetic`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/observations/coverage` | — | `object` | — |
| `/data-quality` | — | `object` | — |
| `/map/layers` | — | `object` | — |
| `/events/statistics` | `include_synthetic` | `object` | — |
| `/events/geojson` | `bbox`, `hazard_type`, `include_synthetic`, `limit` | `object` | — |
| `/events/coverage` | — | `object` | — |
| `/events/quality` | — | `object` | — |
| `/events` | `hazard_type`, `include_synthetic`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/events/{event_id}` | — | `object` | — |
| `/events/{event_id}/sources` | `include_synthetic` | `object` | — |
| `/events/{event_id}/geometry` | — | `object` | — |
| `/events/{event_id}/impacts` | `include_synthetic` | `object` | — |
| `/events/{event_id}/verification` | — | `object` | — |
| `/inventory` | `source_dataset_id`, `include_synthetic`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/inventory/statistics` | — | `object` | — |
| `/aggregate-statistics` | `publication_year`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/climatology/overview` | — | `object` | — |
| `/climatology/baselines` | `product_class`, `include_synthetic`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/climatology/assets` | `variable_id`, `include_synthetic`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/climatology/assets/{asset_id}` | — | `object` | — |
| `/climatology/stations` | `variable_id`, `wmo_eligible_only`, `include_synthetic`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/climatology/coverage` | — | `object` | — |
| `/climatology/quality` | — | `object` | — |
| `/extremes/indices` | — | `object` | — |
| `/extremes/indices/{index_id}` | — | `object` | — |
| `/extremes/annual` | `index_id`, `period_year`, `include_synthetic`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/extremes/seasonal` | `index_id`, `season_code`, `include_synthetic`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/extremes/provinces` | `province_id`, `index_id`, `period_year`, `include_synthetic`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/extremes/evaluation` | `index_id`, `include_synthetic`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/temperature/overview` | `include_synthetic` | `object` | — |
| `/temperature/definitions` | — | `object` | — |
| `/temperature/heatwaves` | `definition_id`, `entity_id`, `year`, `include_synthetic`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/temperature/cold-waves` | `definition_id`, `entity_id`, `year`, `include_synthetic`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/temperature/compound-heat` | `definition_id`, `entity_id`, `year`, `include_synthetic`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/temperature/episodes/{episode_id}` | — | `object` | — |
| `/temperature/frost` | `entity_id`, `year`, `include_synthetic`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/temperature/tropical-nights` | `entity_id`, `year`, `include_synthetic`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/temperature/stations` | `province_id`, `eligible_only`, `include_synthetic`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/temperature/coverage` | `include_synthetic` | `object` | — |
| `/temperature/quality` | `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/precipitation/overview` | `include_synthetic` | `object` | — |
| `/precipitation/definitions` | — | `object` | — |
| `/precipitation/extremes` | `entity_id`, `duration_hours`, `include_synthetic`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/precipitation/windows` | `entity_id`, `duration_hours`, `completeness`, `include_synthetic`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/precipitation/episodes` | `entity_id`, `include_synthetic`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/precipitation/coverage` | `include_synthetic` | `object` | — |
| `/wind/overview` | `include_synthetic` | `object` | — |
| `/wind/definitions` | — | `object` | — |
| `/wind/extremes` | `entity_id`, `include_synthetic`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/wind/gusts` | `entity_id`, `include_synthetic`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/wind/direction` | `entity_id`, `include_synthetic`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/wind/coverage` | `include_synthetic` | `object` | — |
| `/analysis/compound-weather` | `entity_id`, `include_synthetic`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/analysis/extreme-value-readiness` | `entity_id`, `include_synthetic`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/analysis/precipitation-wind-quality` | `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/convection/overview` | `include_synthetic` | `object` | — |
| `/convection/definitions` | — | `object` | — |
| `/convection/cases` | `case_classification`, `include_synthetic`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/convection/cases/{case_id}` | `include_synthetic` | `object` | — |
| `/convection/profiles` | `case_id`, `include_synthetic`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/convection/profiles/{profile_id}` | `include_synthetic`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/convection/instability` | `include_synthetic`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/convection/wind-shear` | `include_synthetic`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/convection/freezing-level` | `include_synthetic`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/convection/helicity` | `include_synthetic`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/convection/tornado-readiness` | — | `object` | — |
| `/convection/hail-readiness` | — | `object` | — |
| `/convection/lightning` | `include_synthetic` | `object` | — |
| `/convection/coverage` | — | `object` | — |
| `/convection/quality` | `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/winter/definitions` | — | `object` | — |
| `/winter/overview` | — | `object` | — |
| `/winter/snowfall` | `station_id`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/winter/snow-depth` | `station_id`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/winter/snow-episodes` | `station_id`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/winter/blizzard` | `station_id`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/winter/freezing-rain` | `station_id`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/winter/precipitation-phase` | `entity_id`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/atmosphere/visibility` | `station_id`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/atmosphere/fog` | `station_id`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/atmosphere/present-weather` | `station_id`, `code_system`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/atmosphere/dust` | — | `object` | — |
| `/atmosphere/dust/cases` | `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/winter/avalanche-readiness` | — | `object` | — |
| `/winter/coverage` | — | `object` | — |
| `/winter/quality` | `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/forecasts/models` | — | `object` | — |
| `/forecasts/overview` | — | `object` | — |
| `/forecasts/runs` | `source_id`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/forecasts/runs/{run_id}` | — | `object` | — |
| `/forecasts/assets` | `forecast_run_id`, `variable_short_name`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/forecasts/assets/{asset_id}` | — | `object` | — |
| `/forecasts/availability` | `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/forecasts/strict-as-of` | — | `object` | — |
| `/forecasts/deterministic` | `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/forecasts/ensemble/members` | `forecast_run_id`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/forecasts/ensemble/statistics` | `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/forecasts/ensemble/exceedance` | `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/forecasts/uncertainty` | — | `object` | — |
| `/forecasts/coverage` | — | `object` | — |
| `/forecasts/quality` | `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/forecasts/readiness` | — | `object` | — |
| `/verification/overview` | — | `object` | — |
| `/verification/studies` | `include_synthetic`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/verification/studies/{study_id}` | — | `object` | — |
| `/verification/pairs` | `study_id`, `variable_id`, `include_synthetic`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/verification/deterministic` | `study_id`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/verification/categorical` | `study_id`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/verification/ensemble` | `study_id`, `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/verification/crps` | `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/verification/brier` | `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/verification/reliability` | `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/verification/rank-histogram` | `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/verification/spread-skill` | `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/verification/baselines` | `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/verification/calibration-readiness` | — | `object` | — |
| `/verification/coverage` | `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/verification/quality` | `limit`, `offset` | `PaginatedDbResponse` | limit / offset |
| `/verification/limitations` | — | `object` | — |
