# AFET360 — Deprem Backend → Codex Frontend Devir Belgesi (EQ-BE1, EQ-BE2 & EQ-BE3)

- **Fazlar:** EQ-BE1 (`ACCEPTED / CLOSED`) · EQ-BE2 (`ACCEPTED / CLOSED`) · EQ-BE3 (`ACCEPTED / CLOSED — DOCUMENTED_PRODUCT_LIMITATION`) · EQ-BE4 (`REVIEW_REQUIRED`)
- **Hedef:** EQ-8A–EQ-8F onaylanmış profesyonel frontend tasarımı **değiştirilmeden (`0` dosya değişikliği)** korunmuş, toplam **`82` salt-okunur GET ucu** (`+6` EQ-BE4) eklenmiştir. Nihai birleşik Codex entegrasyon sözleşmesi için [EARTHQUAKE_FINAL_CODEX_INTEGRATION_HANDOFF.md](EARTHQUAKE_FINAL_CODEX_INTEGRATION_HANDOFF.md) ve [`contracts/earthquake_openapi_eq_be4.json`](contracts/earthquake_openapi_eq_be4.json) dosyalarına bakın.
- **Canlı İnceleme Ortamı:** Frontend `http://127.0.0.1:3021/earthquake` · İzole Salt-Okunur API `http://127.0.0.1:18087` · Kalıcı Volume'lu PostGIS `127.0.0.1:55439` (`afet360_eq_runtime_pgdata`, `AutoRemove=false`, Alembic head `eq_be4_advanced_scientific`).

---

## 1. Mevcut Frontend Uyumluluğu ve Değişmeyen API Sözleşmesi

EQ-BE1 kapsamında hiçbir mevcut GET uç noktası kırılmamış, yeni DB migrasyonu gerekmemiş ve `apps/web/` altında **0** dosya değiştirilmiştir. Tüm 28 Deprem Edge tarayıcı testi (önceden engelli 4 EQ-8C testi dahil) mevcut frontend üzerinde **28/28 PASS** vermiştir.

---

## 2. Kurtarılan Canlı Uç Noktalar ve Gerçek Kayıt Envanteri

| Uç Nokta (`/api/v1/earthquakes/...`) | Önceki (EQ-8F) | Güncel (EQ-BE1) | Etkilenen Frontend Yüzeyi | Hak / Kısıt |
| --- | ---: | ---: | --- | --- |
| `analytics/runs`, `analytics/magnitude-frequency`, `analytics/completeness`, `analytics/gutenberg-richter`, `analytics/spatial-completeness` | `0` | **`3` analiz çalışması** (`eq2-aegean-v1`, `mugla-v1`, `mugla-v2`), `12` $M_c$, `3` GR, `15` mekânsal hücre | `/earthquake/seismicity` | `LOCAL_RESEARCH_ONLY` / `PUBLIC_SERVING_FAIL_CLOSED_REQUIRED` |
| `clustering/runs`, `clustering/clusters`, `clustering/clusters/{id}/members`, `clustering/stability`, `clustering/density`, `clustering/spatial-autocorrelation`, `clustering/fault-association` | `0` | **`3` kümelendirme çalışması** (`ST-DBSCAN` `107` küme / `6.834` gürültü / max `928`, `DBSCAN`, `Exact Prim HDBSCAN N=2000`), `162` küme, `15.026` üyelik, `1` kararlılık, `1` KDE, `1` Moran's I, `1` fay-küme | `/earthquake/clustering` | `LOCAL_RESEARCH_ONLY` / `PUBLIC_SERVING_FAIL_CLOSED_REQUIRED` |
| `aftershocks/sequences` | `4` (Sisam eksik) | **`5` kohort / `4` fiziksel ana şok** (yeni çakışmasız `2020_Samos_Izmir_M3.5_R70km_v2`, `186` uygun artçı) | `/earthquake/aftershocks` | `LOCAL_RESEARCH_ONLY` |
| `research-models/evaluations` | `0` | **`5` retrospektif holdout** (`[0.1, 30]` / `(30, 90]`, `CONDITIONAL_SEQUENTIAL_ONE_STEP_LIKELIHOOD`, `fixed_origin_multistep_forecast=false`, `as_of_eligible=false`) | `/earthquake/aftershocks` (`#aftershock-evaluation`) | `LOCAL_RESEARCH_ONLY` |
| `hazard/ground-motion-scenarios` | `0` | **`3` ASB14 GMM senaryosu** (`2017_bodrum_kos_asb14_illustrative_rock`, `2020_samos_izmir_asb14_illustrative_rock`, `unverified_rupture_fail_closed`) | `/earthquake/ground-motion` (`#ground-scenarios`) | `LOCAL_RESEARCH_ONLY` (referans kaya `Vs30=800 m/s`) |
| `hazard/datasets`, `hazard/curves` | Fallback (`0` DB satırı) | Kalıcı DB'de **`1` ESHM20 dataset** + **`2` PGA aşılma tanımı** (`475` / `2475` yıl) | `/earthquake/ground-motion` | `METADATA_VERIFIED_CC_BY_4_0`; EFEHR `BLOCKED_TLS_CHAIN` |
| `faults/proximity` | `0` | **`11.026` Ege 2B WGS84 fay yakınlığı** | `/earthquake/atlas` & `/earthquake/clustering` | GEM `CC-BY-SA-4.0` + ISC yerel |

---

## 3. Codex İçin İsteğe Bağlı Sonraki Frontend Güncelleme Notları (EQ-BE1 Kapsamı Dışı)

Mevcut frontend zaten tüm kurtarılan verileri hatasız göstermektedir. İleride kullanıcı onaylı bir Codex güncellemesi yapıldığında yalnızca şu kozmetik/metinsel güncellemeler değerlendirilebilir:

1. **`apps/web/app/earthquake/sources/catalogue.ts`:** Kaynak Merkezi'ndeki statik kullanılabilirlik tablosunda `EQ-4/EQ-5`, `holdout` ve `GMM senaryoları` satırları hâlâ EQ-8F dönemindeki `FIXTURE_ONLY` / `ARCHIVE_SUMMARY_ONLY` statik etiketini taşıyabilir; yeni canlı DB kayıtlarıyla uyumlu etiket güncellemesi Codex tarafından yapılabilir (`earthquake-research.spec.ts` satır 40 ile birlikte).
2. **`apps/web/app/earthquake/aftershocks/workspace.tsx`:** Yeni çözülmüş Sisam kohortu (`2020_Samos_Izmir_M3.5_R70km_v2`) ve 5 kalıcı holdout değerlendirmesi canlı olarak seçici ve karşılaştırma tablosunda görünmektedir; istenirse eski `60 km` (`184`) vs `70 km` (`186`) duyarlılık notu arayüz açıklamasına eklenebilir.
3. **BFF & Güvenlik Sınırları Korunur:** Same-origin, loopback, GET allowlist, açık etkinleştirme kapısı ve `private, no-store` başlıkları değişmemiştir.

---

## 4. EQ-BE2 Yeni & Genişletilmiş Backend Uç Noktaları (Codex Entegrasyon Sözleşmesi)

EQ-BE2 ile toplam deprem API ucu **`71`** olmuştur (`63` EQ-7 korunan + `8` yeni EQ-BE2 salt-okunur `GET`). Mevcut `apps/web/` dosyaları değiştirilmeden **28/28 Earthquake Edge PASS** korunmuştur. Codex sonraki frontend fazında aşağıdaki yeni uçları BFF allowlist'ine ekleyerek entegre edebilir:

| # | Yöntem & Yol (`/api/v1/earthquakes/...`) | Yeni Parametreler | Önemli Yanıt Alanları & Birimler | Limit / Hak / Güvenlik | Etkilenen Frontend Bileşeni |
| --- | --- | --- | --- | --- | --- |
| 1 | `GET /canonical-events` *(genişletildi)* | `bbox`, `min_lat`, `max_lat`, `min_lon`, `max_lon`, `provider`, `min_depth_km`, `max_depth_km`, `start_time`, `end_time`, `cursor`, `include_total` | `total_filtered_count`, `next_cursor`, `has_more`, `filter_contract`, `query_budget_ms` | `limit <= 2000`, `SET LOCAL statement_timeout = '8000ms'` (varsayılan DB bağlantısı `3000ms`), antimeridian `HTTP 422`, ISC `LOCAL_RESEARCH_ONLY` | `apps/web/app/earthquake/atlas/` |
| 2 | `GET /canonical-events/temporal-aggregation` *(yeni)* | `snapshot_label`, `bucket` (`DAY`/`WEEK`/`MONTH`/`YEAR`), `bbox`, `provider`, `min_mag`, `max_mag`, `min_depth_km`, `max_depth_km`, `start_time`, `end_time` | `buckets[{bucket_start_utc, bucket_end_utc, event_count, max_magnitude, mean_depth_km}]`, `total_filtered_count`, `sum_of_buckets`, `reconciled`, `interval_semantics` (`HALF_OPEN_UTC_[start,end)`) | Tam katalog kapsamı (`48.934` Muğla v2 → `203` ay, `~18.3 ms` SQL), `LOCAL_RESEARCH_ONLY` | `apps/web/app/earthquake/atlas/` (Zaman Çizelgesi) |
| 3 | `GET /analytics/tinti-mulargia` *(yeni)* | `snapshot_label`, `analysis_run_id` | `items[{b_value, b_value_uncertainty, mc_value, sample_size, delta_m, aki_utsu_comparison}]` | 3 kalıcı snapshot (`eq2-aegean-v1`, `mugla-v1`, `mugla-v2`), `LOCAL_RESEARCH_ONLY` | `apps/web/app/earthquake/seismicity/` |
| 4 | `GET /analytics/temporal-completeness` *(yeni)* | `snapshot_label`, `method` (`MAXC`/`GFT_90`/`MBS`), `analysis_run_id` | `items[{window_start_utc, window_end_utc, overlap_policy, gap_days_from_previous, mc_value, mc_uncertainty, sample_size, status}]` | 30 örtüşmesiz UTC pencere (`15` Ege + `15` Muğla v2), `LOCAL_RESEARCH_ONLY` | `apps/web/app/earthquake/seismicity/` |
| 5 | `GET /clustering/runs` *(genişletildi)* | `include_approximate` *(varsayılan `false`)* | Varsayılan `false` mevcut EQ-8C uyumluluğunu (`3` çalışma, `ST_DBSCAN` ilk sırada) korur; `true` olduğunda `11.026` olaylık `APPROXIMATE_SPARSE_KNN_MST` çalışması da döner | `approximation_status`, `algorithm_version`, `random_seed` zorunlu; `LOCAL_RESEARCH_ONLY` | `apps/web/app/earthquake/clustering/` |
| 6 | `GET /clustering/runs/{run_id}/members-geojson` *(yeni)* | `cluster_label`, `include_noise`, `bbox`, `limit` (`<= 2000`), `offset` | GeoJSON `FeatureCollection` (`Point`), `properties{canonical_event_id, cluster_label, is_noise, magnitude, depth_km, origin_time_utc}`, `total_matching`, `counts_summary` | Sayfalı, `limit <= 2000`, `LOCAL_RESEARCH_ONLY` | `apps/web/app/earthquake/clustering/` & `atlas/` |
| 7 | `GET /clustering/clusters/{cluster_id}/details` *(yeni)* | — | `cluster`, `run`, `depth_stats_km`, `magnitude_stats`, `time_span_utc`, `bbox_wgs84`, `sample_members` | Tekil küme inceleyicisi, `LOCAL_RESEARCH_ONLY` | `apps/web/app/earthquake/clustering/` |
| 8 | `GET /aftershocks/sequences/{sequence_id}/members` *(yeni)* | `eligible_only`, `limit` (`<= 2000`), `offset` | `items[{canonical_event_id, origin_time_utc, delta_t_days, distance_km, magnitude, depth_km, is_eligible_for_fit, exclusion_reason}]`, `counts{total, eligible, below_mc}` | `5` kohort / `6.656` aday (`3.898` uygun + `2.758` `BELOW_MC`, ana şok hariç), `LOCAL_RESEARCH_ONLY` | `apps/web/app/earthquake/aftershocks/` |
| 9 | `GET /aftershocks/sequences/{sequence_id}/observed-series` *(yeni)* | `binning_scheme` (`DAILY_1D`/`THREE_DAY_3D`/`SIX_HOUR_6H`), `eligible_only` | `series[{binning_scheme, origin_time_utc, total_member_count, sum_of_bins, reconciled, bins[{bin_start_days, bin_end_days, count, rate_per_day}]}]` | `15` seri (`5×3`), `5/5 reconciled=true`, `LOCAL_RESEARCH_ONLY` | `apps/web/app/earthquake/aftershocks/` (Omori–Utsu / ETAS üst üste grafik) |
| 10 | `GET /provenance/lineage` *(yeni)* | `snapshot_label`, `provider_code` | `snapshots[{snapshot_label, canonical_event_count, reconciliation_runs, acquisition_runs, source_revisions, rights_summary}]`, `lineage_verification` (`VERIFIED_FK_AND_MANIFEST_ONLY`, `synthetic_edges_allowed=false`) | Yalnızca doğrulanmış FK ve manifest bağları; sahte AOI bağı üretilmez | `apps/web/app/earthquake/sources/` |

### 4.1 Codex İçin Önerilen Sonraki UI Regresyon Kontrol Listesi
- **BFF Allowlist (`apps/web/app/api/earthquake/[...path]/route.ts`):** Yukarıdaki 8 yeni salt-okunur GET yolu eklenmeli; `POST/PUT/DELETE` reddi, loopback kısıtı ve `private, no-store` korunmalıdır.
- **Atlas:** `bbox` + `provider` + `depth` + `cursor` sayfalama ile `total_filtered_count` ve `/canonical-events/temporal-aggregation` tam katalog zaman çizelgesi bağlantısı (UTC sınırları ve boş filtre durumu dahil).
- **Sismisite:** Tinti–Mulargia vs Aki–Utsu yan yana karşılaştırma ve zamansal $M_c(t)$ pencere grafiği (`overlap_policy=NON_OVERLAPPING_UTC`).
- **Kümelendirme:** `?include_approximate=true` seçeneğiyle `APPROXIMATE_SPARSE_KNN_MST` (`11.026` olay) seçimi, `ARI=0.9850` / `AMI=0.9897` doğrulama etiketi, üye+gürültü GeoJSON katmanı ve ikinci fay null modeli (`HOMOGENEOUS_SPATIAL_POISSON`, `p=0.005`) karşılaştırması.
- **Artçı Deprem:** Gözlenen artçı histogramı (`observed-series`) ile Omori–Utsu / ETAS eğrilerinin aynı UTC gün ekseninde çizimi ve üye tablosu (`members`).
- **Kaynak Merkezi:** `/provenance/lineage` üzerinden doğrulanmış FK/manifest zinciri görünümü ve `LOCAL_RESEARCH_ONLY` / `PUBLIC_SERVING_FAIL_CLOSED_REQUIRED` hak etiketleri.

---

## 5. EQ-BE3 Sayısal ESHM20 Sismik Tehlike Entegrasyonu (Codex Ground Motion Handoff)

EQ-BE3 ile toplam deprem API ucu **`76`** olmuştur (`71` korunan + **`5`** yeni EQ-BE3 salt-okunur `GET`). Mevcut `apps/web/` altında **`0` dosya değişikliği** yapılmıştır. Codex ileride kullanıcı onayıyla `/earthquake/ground-motion` ve `/earthquake/sources` ekranlarına aşağıdaki gerçek doğrulanmış ürünleri bağlayabilir:

| # | Yöntem & Yol (`/api/v1/earthquakes/...`) | Parametreler | Yanıt & Bilimsel Alanlar | Durum & Haklar | Codex UI Bileşeni |
| --- | --- | --- | --- | --- | --- |
| 1 | `GET /hazard/products` | `aoi` | 3×2 ürün matrisi (`PGA`, `SA_0_2S`, `SA_1_0S` × `475` / `2475` [gerçek `2499.51`] yıl), `availability_status`, `psha_gmm_distinction_note` | `PGA` & `SA_0_2S` harita `VERIFIED_AVAILABLE`; `SA_1_0S` harita `BLOCKED`; tüm 3 IMT eğrileri `VERIFIED_AVAILABLE`; `CC-BY-4.0` | Ground Motion Ürün Matrisi & Seçici |
| 2 | `GET /hazard/numerical-curves` | `aoi`, `location_label`, `imt`, `aggregation_type`, `limit<=50`, `offset` | `252` doğrulanmış eğri (`12` konum / `14` yerli düğüm), `curve_points` (`iml` `g`, `poe_50yr`), ayrı `derived_poisson_points` (`P_1`, `lambda`, `T_R`), `mean` + `q05/q16/q50/q84/q95`, `Vs30=800 m/s` | **`READY`** (`CC-BY-4.0`, DOI `10.12686/a15`) | Gerçek Tehlike Eğrisi Grafiği (Log-Log) + Epistemik Bantlar |
| 3 | `GET /hazard/numerical-curves/{curve_id}` | `curve_id` | Tekil eğri + tam doğrulama & `source_sha256`/`content_sha256` kökeni | **`READY`** | Eğri İnceleyici & Metodoloji Paneli |
| 4 | `GET /hazard/rasters` | `aoi`, `imt`, `return_period_years` | **`8` doğrulanmış COG** (`PGA` & `SA_0_2S` × `475`/`2475` yıl × Ege + Muğla), `bounds_wgs84`, `EPSG:4326`, `0.1°`, `nodata_value=-9999.0`, `min/max/mean`, `legend_metadata`, `cog_sha256` | **`READY`** (`4/6` harita; `SA_1_0S` harita `BLOCKED`) | MapLibre Sayısal Tehlike Katmanı & Lejand |
| 5 | `GET /hazard/rasters/{raster_id}/sample` | `lat`, `lon` | `1×1` windowed COG nokta sorgusu; NoData → `is_nodata: true, value: null` (asla `0.0`); path traversal → `403` | **`READY`** (`CC-BY-4.0`) | Harita Tıklama / Referans Kaya Nokta İnceleyici |

### 5.1 Zorunlu Bilimsel UX Sınırları (Codex İçin)
- `SA(1.00s)` ızgara haritası `BLOCKED` olarak gösterilmeli, `READY` etiketi yalnızca gerçekten edinilen `PGA` ve `SA(0.20s)` haritaları ile 3 IMT'nin 252 eğrisi için kullanılmalıdır.
- Referans kaya (`Vs30 = 800 m/s`, EC8 Site Class A) PSHA çıktıları ile 3 EQ-7R ASB14 GMM senaryosu **asla** aynı model çıktısı gibi sunulmamalıdır.
- `NoData` değeri sıfır tehlike olarak boyanmamalı; `research_only=true`, `official_warning=false`, `as_of_eligible=false` ve Danciu et al. (2021) `CC-BY-4.0` atıfı görünür olmalıdır.
