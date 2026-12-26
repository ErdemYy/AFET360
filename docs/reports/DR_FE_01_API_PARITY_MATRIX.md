# DR-FE-01 · API eşleşmesi

Çalışan FastAPI `/openapi.json` çıktısında `/api/v1/drought/` altında 190 yol, 190 GET ve sıfır yazma işlemi doğrulandı. Devir matrisindeki yol kümesiyle simetrik fark boş. Tüm 200 şemaları açık nesne tipinde. İstemci uç adını ve sorgu alanlarını [sözleşmeden](../../apps/web/lib/drought-contract.json) okur. Zod sayfa zarfını denetler, satır alanları dinamik kalır.

İzole PostGIS, dr_0010_forecast_verification, kalıcı araştırma kaydı yok. Kimlik gerektirmeyen 182 istek doğrudan API'de sıralı denendi. Ardından web geçidinde aynı yollar ve katalogdan alınan bir gösterge kimliği denendi. Sayfalı sorgularda limit 1 kullanıldı. Web sonucu 177 HTTP 200, 6 HTTP 503, gerçek kimliği olmayan 7 detay isteği NOT_RUN. Bu tarama yalnız QA içindir. HTTP 200, bilimsel verinin dolu olduğunu göstermez.

## Sözleşme farkları

- Genel bakış için /overview yerine geography/coverage, compound/status, model-status ve gösterge serileri kullanıldı. /spi/* örnekleri meteorological/*, /et0/methods örneği evapotranspiration/methods, /vegetation/sources örneği vegetation/products ile karşılandı.
- geography/provinces yanıtında koordinat veya poligon yok. Havza geometrisi tekil GeoJSON metni, grid hücreleri merkez noktasıdır. Ulusal raster, şiddet poligonu ve sunucuda ortak tarih filtresi yok. Şiddet dağılımında yalnız meteorological/severity için ym sunulur. SPI serilerinde varsayılan etkin V2 uygulanır. Şiddet özetinde revizyon filtresi yok, satırın baseline_id bilgisi korunur.
- Tablodaki altı 503 için PostgreSQL parametre türü belirlenemedi hatası gözlendi. Havza listesinde HYDROBASINS_RESEARCH ile de 503 alındı. API veya DB erişim hatası görünür, boş sonuç varsayılmaz. Backend değiştirilmedi.
- Kaynak kataloğu CONNECTED_EMPTY ile birlikte dolu olabilir. Ölçüm sayısı olarak kullanılmaz. Kayıt varlığı CONNECTED_POPULATED üzerinden CONNECTED_WITH_DATA olarak gösterilir. Genel ayrıntılarda API teknik adları ve sağlayıcı metinleri korunur.
- UI sütunu doğrudan başvurulan yolu gösterir. Sözleşmeye dahil olmak kullanıcı ekranında otomatik çağrı anlamına gelmez.

| GET son eki | Sorgu anahtarları | UI | Web HTTP |
|---|---|---|---|
| `acquisition/packages` | state, limit, offset | — | 503 |
| `acquisition/status` | — | Evet | 200 |
| `agricultural-drought/land-cover` | include_synthetic, limit, offset | — | 200 |
| `agricultural-drought/readiness` | — | Evet | 200 |
| `assets` | source_id, limit, offset | Evet | 503 |
| `assets/{asset_id}` | — | Evet | NOT_RUN |
| `baseline-definitions` | limit, offset | Evet | 200 |
| `baselines/readiness` | limit, offset | — | 200 |
| `capabilities` | — | Evet | 200 |
| `compound/agreement` | window_months, include_synthetic, limit, offset | Evet | 200 |
| `compound/basins` | window_months, period_role, include_synthetic, limit, offset | — | 200 |
| `compound/cross-hazard-handoffs` | — | — | 200 |
| `compound/data-quality` | limit, offset | — | 200 |
| `compound/disagreement` | window_months, include_synthetic, limit, offset | Evet | 200 |
| `compound/episodes` | entity_id, include_synthetic, limit, offset | — | 200 |
| `compound/flash/eddi-sesr-readiness` | — | Evet | 200 |
| `compound/flash/events` | pilot_region_id, depth_method_id, include_synthetic, limit, offset | Evet | 200 |
| `compound/flash/pentad-percentiles` | pilot_region_id, depth_method_id, include_synthetic, limit, offset | Evet | 200 |
| `compound/flash/pilot-regions` | — | Evet | 200 |
| `compound/heat-drought` | entity_id, include_synthetic, limit, offset | — | 200 |
| `compound/indicators` | include_synthetic, limit, offset | Evet | 200 |
| `compound/map/layers` | — | Evet | 200 |
| `compound/method-fingerprint` | — | — | 200 |
| `compound/modis-overlap` | pilot_region_id, include_synthetic, limit, offset | — | 200 |
| `compound/provinces` | window_months, period_role, include_synthetic, limit, offset | Evet | 200 |
| `compound/sensitivity` | window_months, include_synthetic, limit, offset | Evet | 200 |
| `compound/state` | entity_type, entity_id, window_months, include_synthetic, limit, offset | Evet | 200 |
| `compound/status` | — | Evet | 200 |
| `compound/timeseries` | entity_type, entity_id, window_months, period_role, include_synthetic, limit, offset | Evet | 200 |
| `cross-hazard-handoffs` | limit, offset | — | 200 |
| `data-quality` | limit, offset | Evet | 200 |
| `evapotranspiration/methods` | — | Evet | 200 |
| `evapotranspiration/provider-pev` | entity_id, include_synthetic, limit, offset | Evet | 200 |
| `evapotranspiration/readiness` | method_id, include_synthetic, limit, offset | — | 200 |
| `evapotranspiration/summary` | method_id, include_synthetic, limit, offset | — | 200 |
| `evapotranspiration/timeseries` | entity_id, method_id, start_ym, end_ym, include_synthetic, limit, offset | Evet | 200 |
| `forecasts/calibration-readiness` | — | Evet | 200 |
| `forecasts/climatologies` | include_synthetic, limit, offset | — | 200 |
| `forecasts/coverage` | limit, offset | — | 200 |
| `forecasts/data-quality` | — | — | 200 |
| `forecasts/ensemble` | include_synthetic, limit, offset | — | 200 |
| `forecasts/grid` | limit, offset | — | 200 |
| `forecasts/indicators` | include_synthetic, limit, offset | — | 200 |
| `forecasts/map/layers` | — | — | 200 |
| `forecasts/onset-recovery` | — | — | 200 |
| `forecasts/prospective-capture` | include_synthetic, limit, offset | — | 200 |
| `forecasts/runs` | data_class, include_synthetic, limit, offset | Evet | 200 |
| `forecasts/runs/{run_id}` | include_synthetic | Evet | NOT_RUN |
| `forecasts/sources` | include_synthetic, limit, offset | Evet | 200 |
| `forecasts/spei-readiness` | — | Evet | 200 |
| `forecasts/spi` | window_months, include_synthetic, limit, offset | — | 200 |
| `forecasts/strict-as-of` | — | Evet | 200 |
| `forecasts/systems` | — | Evet | 200 |
| `forecasts/verification/baselines` | limit, offset | Evet | 200 |
| `forecasts/verification/categorical` | include_synthetic, limit, offset | Evet | 200 |
| `forecasts/verification/deterministic` | include_synthetic, limit, offset | Evet | 200 |
| `forecasts/verification/pairs` | include_synthetic, limit, offset | — | 200 |
| `forecasts/verification/probabilistic` | include_synthetic, limit, offset | Evet | 200 |
| `forecasts/verification/reliability` | include_synthetic, limit, offset | — | 200 |
| `forecasts/verification/spread-skill` | include_synthetic, limit, offset | — | 200 |
| `geography/basins` | basin_source_type, limit, offset | Evet | 503 |
| `geography/basins/{basin_id}` | — | Evet | NOT_RUN |
| `geography/basins/{basin_id}/geometry` | — | Evet | NOT_RUN |
| `geography/coverage` | — | Evet | 200 |
| `geography/overview` | — | — | 200 |
| `geography/provinces` | limit, offset | Evet | 200 |
| `grids` | limit, offset | Evet | 200 |
| `grids/crosswalk` | target_group, target_level_tag, limit, offset | — | 503 |
| `grids/{grid_id}/cells` | bbox, limit, offset | Evet | NOT_RUN |
| `hydrological/basins` | entity_id, include_synthetic, limit, offset | Evet | 200 |
| `hydrological/coverage` | include_synthetic | Evet | 200 |
| `hydrological/data-quality` | — | — | 200 |
| `hydrological/episodes` | entity_id, indicator_id, include_synthetic, limit, offset | — | 200 |
| `hydrological/groundwater/readiness` | — | — | 200 |
| `hydrological/map/layers` | — | — | 200 |
| `hydrological/propagation` | include_synthetic, limit, offset | — | 200 |
| `hydrological/provinces` | entity_id, include_synthetic, limit, offset | Evet | 200 |
| `hydrological/runoff/anomalies` | entity_id, include_synthetic, limit, offset | — | 200 |
| `hydrological/runoff/climatology` | baseline_id, entity_id, include_synthetic, limit, offset | — | 200 |
| `hydrological/runoff/timeseries` | entity_type, entity_id, revision_tag, include_synthetic, limit, offset | Evet | 200 |
| `hydrological/snow/cover` | entity_id, include_synthetic, limit, offset | — | 200 |
| `hydrological/snow/drought` | entity_id, include_synthetic, limit, offset | Evet | 200 |
| `hydrological/snow/swe` | entity_id, include_synthetic, limit, offset | Evet | 200 |
| `hydrological/sources` | — | — | 200 |
| `hydrological/sri/baselines` | — | Evet | 200 |
| `hydrological/sri/timeseries` | baseline_id, entity_id, window_months, aggregation_approach, include_synthetic, limit, offset | Evet | 200 |
| `hydrological/ssi` | point_id, include_synthetic, limit, offset | — | 200 |
| `hydrological/streamflow/points` | include_synthetic, limit, offset | — | 200 |
| `hydrological/streamflow/timeseries` | point_id, include_synthetic, limit, offset | — | 200 |
| `hydrological/surface-water` | roi_id, include_synthetic, limit, offset | Evet | 200 |
| `hydrological/tws` | include_synthetic, limit, offset | — | 200 |
| `impacts/agriculture/anomalies` | crop_id, period_role, include_synthetic, limit, offset | Evet | 200 |
| `impacts/agriculture/calendars` | crop_id, limit, offset | — | 200 |
| `impacts/agriculture/correlations` | crop_id, include_synthetic, limit, offset | — | 200 |
| `impacts/agriculture/crops` | limit, offset | — | 200 |
| `impacts/agriculture/production` | crop_id, entity_type, include_synthetic, limit, offset | Evet | 200 |
| `impacts/agriculture/yield` | crop_id, include_synthetic, limit, offset | Evet | 200 |
| `impacts/basins` | include_synthetic, limit, offset | — | 200 |
| `impacts/coverage` | limit, offset | — | 200 |
| `impacts/data-quality` | — | Evet | 200 |
| `impacts/economic` | economic_class, include_synthetic, limit, offset | Evet | 200 |
| `impacts/events` | include_synthetic, limit, offset | Evet | 200 |
| `impacts/events/{event_id}` | include_synthetic | Evet | NOT_RUN |
| `impacts/label-readiness` | include_synthetic, limit, offset | — | 200 |
| `impacts/map/layers` | — | — | 200 |
| `impacts/model-readiness` | — | Evet | 200 |
| `impacts/observations` | impact_domain, include_synthetic, limit, offset | — | 200 |
| `impacts/provinces` | include_synthetic, limit, offset | — | 200 |
| `impacts/reconciliation` | include_synthetic, limit, offset | Evet | 200 |
| `impacts/sources` | include_synthetic, limit, offset | Evet | 200 |
| `impacts/water-resources` | include_synthetic, limit, offset | Evet | 200 |
| `indicators` | limit, offset | — | 200 |
| `indicators/{indicator_id}` | — | Evet | 200 |
| `land-cover/classes` | limit, offset | — | 200 |
| `land-cover/coverage` | — | — | 200 |
| `land-cover/summaries` | entity_type, limit, offset | — | 503 |
| `map/layers` | — | — | 200 |
| `meteorological/anomalies` | entity_id, window_months, limit, offset | Evet | 200 |
| `meteorological/area-summary` | window_months, limit, offset | — | 200 |
| `meteorological/baselines` | limit, offset | Evet | 200 |
| `meteorological/basins` | window_months, baseline_id, aggregation_approach, include_synthetic, limit, offset | Evet | 200 |
| `meteorological/comparisons` | limit, offset | — | 200 |
| `meteorological/deficits` | entity_id, limit, offset | — | 200 |
| `meteorological/definitions` | — | — | 200 |
| `meteorological/episodes` | window_months, entity_type, severity, baseline_id, include_synthetic, limit, offset | Evet | 200 |
| `meteorological/episodes/{episode_id}` | — | Evet | NOT_RUN |
| `meteorological/fit-quality` | limit, offset | Evet | 200 |
| `meteorological/limitations` | — | — | 200 |
| `meteorological/map/layers` | — | — | 200 |
| `meteorological/overview` | — | Evet | 200 |
| `meteorological/percentiles` | entity_id, limit, offset | — | 200 |
| `meteorological/provinces` | window_months, baseline_id, aggregation_approach, include_synthetic, limit, offset | Evet | 200 |
| `meteorological/severity` | window_months, ym, limit, offset | Evet | 200 |
| `meteorological/spi` | window_months, entity_type, entity_id, baseline_id, aggregation_approach, include_synthetic, limit, offset | — | 200 |
| `meteorological/spi/assets` | limit, offset | — | 200 |
| `meteorological/spi/coverage` | window_months, limit, offset | Evet | 200 |
| `meteorological/spi/timeseries` | entity_id, window_months, start_ym, end_ym, baseline_id, aggregation_approach, include_synthetic, limit, offset | Evet | 200 |
| `methodologies` | — | — | 200 |
| `model-status` | — | Evet | 200 |
| `observations/coverage` | limit, offset | Evet | 200 |
| `observations/monthly-availability` | source_id, limit, offset | — | 503 |
| `quality/station-grid-comparison` | limit, offset | — | 200 |
| `scientific-readiness` | — | Evet | 200 |
| `soil-moisture/anomalies` | layer_id, entity_id, include_synthetic, limit, offset | Evet | 200 |
| `soil-moisture/basins` | ssmi_baseline_id, window_months, aggregation_approach, include_synthetic, limit, offset | — | 200 |
| `soil-moisture/climatology` | layer_id, entity_id, include_synthetic, limit, offset | — | 200 |
| `soil-moisture/coverage` | layer_id, include_synthetic, limit, offset | Evet | 200 |
| `soil-moisture/cross-source-comparison` | include_synthetic, limit, offset | — | 200 |
| `soil-moisture/data-quality` | ssmi_baseline_id, include_synthetic, limit, offset | — | 200 |
| `soil-moisture/episodes` | ssmi_baseline_id, layer_id, include_synthetic, limit, offset | — | 200 |
| `soil-moisture/layers` | — | Evet | 200 |
| `soil-moisture/map/layers` | — | — | 200 |
| `soil-moisture/percentiles` | layer_id, entity_id, include_synthetic, limit, offset | — | 200 |
| `soil-moisture/provinces` | ssmi_baseline_id, window_months, aggregation_approach, include_synthetic, limit, offset | Evet | 200 |
| `soil-moisture/root-zone` | entity_id, start_ym, end_ym, include_synthetic, limit, offset | Evet | 200 |
| `soil-moisture/spatial-summaries` | ssmi_baseline_id, aggregation_approach, include_synthetic, limit, offset | — | 200 |
| `soil-moisture/spi-spei-ssmi-comparison` | include_synthetic, limit, offset | — | 200 |
| `soil-moisture/ssmi/baselines` | include_synthetic, limit, offset | Evet | 200 |
| `soil-moisture/ssmi/timeseries` | ssmi_baseline_id, entity_id, window_months, aggregation_approach, include_synthetic, limit, offset | Evet | 200 |
| `soil-moisture/timeseries` | layer_id, entity_id, start_ym, end_ym, include_synthetic, limit, offset | Evet | 200 |
| `sources` | category, limit, offset | Evet | 200 |
| `spei/baselines` | include_synthetic, limit, offset | Evet | 200 |
| `spei/basins` | spei_baseline_id, window_months, include_synthetic, limit, offset | — | 200 |
| `spei/data-quality` | spei_baseline_id, include_synthetic, limit, offset | — | 200 |
| `spei/episodes` | spei_baseline_id, window_months, include_synthetic, limit, offset | — | 200 |
| `spei/limitations` | — | Evet | 200 |
| `spei/map/layers` | — | — | 200 |
| `spei/provinces` | spei_baseline_id, window_months, include_synthetic, limit, offset | Evet | 200 |
| `spei/spatial-summaries` | spei_baseline_id, window_months, aggregation_approach, include_synthetic, limit, offset | — | 200 |
| `spei/spi-comparison` | window_months, include_synthetic, limit, offset | Evet | 200 |
| `spei/timeseries` | spei_baseline_id, entity_id, window_months, start_ym, end_ym, include_synthetic, limit, offset | Evet | 200 |
| `spei/validation` | limit, offset | — | 200 |
| `taxonomy` | limit, offset | — | 200 |
| `variables` | limit, offset | — | 200 |
| `vegetation/climatology` | baseline_id, region_id, variable_id, include_synthetic, limit, offset | — | 200 |
| `vegetation/coverage` | include_synthetic | Evet | 200 |
| `vegetation/cross-indicator` | region_id, driver_indicator, include_synthetic, limit, offset | — | 200 |
| `vegetation/episodes` | region_id, include_synthetic, limit, offset | — | 200 |
| `vegetation/evaporative-stress` | spatial_entity_type, spatial_entity_id, include_synthetic, limit, offset | — | 200 |
| `vegetation/indices` | baseline_id, region_id, period_role, include_synthetic, limit, offset | Evet | 200 |
| `vegetation/land-cover` | region_id, include_synthetic, limit, offset | — | 200 |
| `vegetation/limitations` | — | — | 200 |
| `vegetation/lst-observations` | region_id, obs_year, obs_month, revision_tag, include_synthetic, limit, offset | — | 200 |
| `vegetation/products` | — | Evet | 200 |
| `vegetation/tci` | baseline_id, region_id, include_synthetic, limit, offset | Evet | 200 |
| `vegetation/vci` | baseline_id, region_id, include_synthetic, limit, offset | Evet | 200 |
| `vegetation/vhi` | baseline_id, region_id, include_synthetic, limit, offset | Evet | 200 |
| `vegetation/vi-observations` | region_id, obs_year, obs_month, revision_tag, include_synthetic, limit, offset | Evet | 200 |
| `water-balance` | et_method_id, entity_type, entity_id, include_synthetic, limit, offset | Evet | 200 |
| `water-balance/anomalies` | et_method_id, entity_id, include_synthetic, limit, offset | — | 200 |

## Uygulama rolüyle ek doğrulama

İlk HTTP tablosu izole kurulumun veritabanı sahibi ile alınmıştır. İkinci temiz PostGIS üzerinde aynı migration sonrası uygulama rolüyle 320 px genişlikte 94 panel seçimi denendi. Bitki stresi için products, vi-observations, vci, tci, vhi, coverage ve indices 503 verdi. PostgreSQL yetki denetiminde 10 uydu ve bitki tablosunda SELECT eksikti. Bu durum veri yokluğu olarak yorumlanmamalıdır.

Yalnız geçici önizleme veritabanında bu on tablo için okuma izni verildi. 94 panel seçiminin tekrarında 93 yanıt başarılı oldu, assets sorgusu 503 kaldı. Bu ikinci kontrol katman ve kayıt detay isteklerini içermez. Yukarıdaki altı varsayılan sorgu sorunu sürüyor. Kalıcı kullanıcı DB’si, rol tanımları içeren proje dosyaları, backend ve migration değiştirilmedi. Standart kurulumdaki yetkiler backend incelemesi gerektiriyor.

## Görsel kabulün kapsamı

Kullanıcı [PR #44](https://github.com/ErdemYy/AFET360/pull/44) kapsamındaki 12 ekranı görsel olarak inceledi ve kabul etti. Görsel durum **`USER_VISUAL_ACCEPTED`**, bilimsel ve teknik durum **`REVIEW_REQUIRED_WITH_LIMITATIONS`**. Görsel kabul sürümü `bc3edd54e2915ad757201b6be1c660c1644a6cc1` · [Full CI 51949309713](https://github.com/ErdemYy/AFET360/actions/runs/51949309713) `SUCCESS`. Görsel kabul, yukarıdaki API ve tablo izin sorunlarını kapatmaz. Dolu gerçek PostGIS doğrulaması ve Graphify `NOT_RUN`.
