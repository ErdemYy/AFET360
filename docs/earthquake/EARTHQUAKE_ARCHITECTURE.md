# AFET360 Deprem Modülü — Mevcut Altyapı Denetimi ve Backend Mimarisi (EQ-0)

Bu belge, mevcut kabul edilmiş `main` (`01c7b99b243de47cac9e4471cf4b19e30781a492`) üzerindeki deprem bileşenlerinin denetimini, yeniden kullanılabilecek çekirdek altyapıyı, eksikleri, modüler monolit backend tasarımını, aday migration planını ve aday API sözleşmelerini tanımlar. **EQ-0 kapsamında yeni mikroservis kurulmaz, veritabanı migration'ı uygulanmaz ve production API ucu geliştirilmez.**

---

## 1. Mevcut Deprem Altyapısı Denetimi (`main` @ `01c7b99`)

AFET360 ana deposunda Phase 1B, 2A, 2D, 3A ve 3B kapsamında önemli bir deprem temeli halihazırda mevcuttur. Aşağıdaki tablo neyin gerçek olarak desteklendiğini, neyin yeniden kullanılabileceğini ve neyin eksik olduğunu özetler:

| Bileşen | Mevcut Dosya / Kaynak | Şu Anda Gerçek Desteklenen İşlev | Yeniden Kullanım | Eksik / EQ-1+ Gereksinimi |
| --- | --- | --- | --- | --- |
| **USGS Client & Pilot** | `apps/api/afet360_api/operational/earthquake.py`, `scripts/earthquake_pilot.py` | Sabit 2017-07-20 Bodrum–Kos penceresi (`catalog=us`, `net=us`, `limit=5`, `64 KiB` bütçe, Muğla bbox) için sınırlı FDSN GeoJSON çekimi ve hak kapısı (`may_persist`). | **Korunur ve genişletilir.** | Çok dönemli sayfalı tarihsel edinim, tam kalite alanları (`nst`, `gap`, `rms`, `dmin`, `ids`), EMSC ve ISC FDSN adaptörleri. |
| **AFAD Bağlantısı** | `apps/api/afet360_api/operational/probe_targets.py`, `earthquake.py` | Katı TLS doğrulamalı `servisnet.afad.gov.tr/apigateway/deprem/apiv2/event/filter` metadata probu (HTTP 200) ve sentetik JSON ayrıştırıcı (`parse_catalog(..., "afad")`). | **Korunur.** | Kalıcı saklama/yeniden dağıtım hak onayı (`BLOCKED_RIGHTS_UNKNOWN`), gerçek AFAD tarihsel sorgu parametre doğrulaması. |
| **Earthquake Storage & Migration** | `earthquake_storage.py`, `infrastructure/alembic/versions/0007_earthquake_catalog.py` | Append-only `operational.earthquake_revisions` ve `operational.earthquake_ingestions` tabloları; `science.source_revisions`, `provenance_records` ve `observations` bağlantısı; advisory lock + immutable trigger. | **Korunur (mevcut 1 USGS olay/1 revizyon bozulmaz).** | Çok kaynaklı sağlayıcı kayıtları, `canonical_events`, uzlaştırma adayları, aktif faylar, $M_c$/GR/küme/artçı/tehlike analiz tabloları. |
| **Hazard Event Registry & Core Science** | `apps/api/afet360_api/science/{sources,observations,communication,spatial,models}.py` | `SourceDataset`, `SourceRevision`, `ProvenanceRecord`, `HazardEvent` (`HazardType.EARTHQUAKE`), `EventCluster`, `SpatialCoverage`, `RiskAssessment`, `OfficialAlert`, `ResearchAdvisory`. | **Doğrudan yeniden kullanılır.** | `EventCluster` ve `HazardEvent` için deprem özelinde fiziksel tablo bağlantıları ve analitik projeksiyonlar. |
| **PostGIS Mekânsal Sorgular** | `apps/api/afet360_api/science/geospatial_queries.py`, `geospatial_routes.py`, `0009_geospatial.py` | WGS84 (`SRID 4326`) nokta/poligon saklama, `EPSG:32635` grid eşleme, `ST_Intersects` bbox filtreleme, 1 USGS episantrının Muğla grid'ine bağlanması. | **Yeniden kullanılır.** | Deprem AOI v1 (Ege / Muğla offshore), aktif fay `MultiLineString` GiST indeksleri ve jeodezik fay mesafesi sorguları. |
| **Mevcut Earthquake API** | `apps/api/afet360_api/operational/earthquake_routes.py` | Salt okunur `GET /api/v1/earthquakes/{status,sources,events,events/{event_id},events/{event_id}/revisions}` (yalnız izinli `provider='usgs'`, `as_of_eligible=false`, `official_warning=false`). | **Geriye uyumlu korunur.** | Uzlaştırılmış katalog, sismisite özeti, MFD, derinlik, $M_c$, fay geometrisi, kümeler, artçı ve tehlike metadata uçları (`EQ-7`). |
| **MapLibre Deprem Katmanı** | `apps/web/app/workspace/{catalog.ts,map-view.tsx}` | `usgs` gözlem katmanı (mor katalog episantrı, revizyon detayı). | **EQ-0–EQ-7 boyunca DONDURULMUŞTUR (Frontend Freeze).** | Profesyonel deprem arayüzü `EQ-8` aşamasında Codex tarafından geliştirilecektir. |
| **Mevcut Testler** | `tests/api/test_earthquake_catalog.py` | Sağlayıcı hak kapısı, zaman semantiği, revizyon/replay/rollback ve salt okunur API regresyon testleri (Phase 2D'de 49 hedefli test). | **Korunur ve genişletilir.** | EQ-1–EQ-7 birim, entegrasyon ve bilimsel doğrulama testleri. |

---

## 2. Backend Mimarisi (Mevcut Modüler Monolit Üzerinde)

AFET360'ın onaylanmış **FastAPI + PostgreSQL/PostGIS + Leased Background Workers** modüler monolit mimarisi korunur; yeni mikroservis açılmaz. Tüm yeni deprem modülü kodu `apps/api/afet360_api/earthquake/` altında toplanır ve ortak `science/` ile `operational/` katmanlarını çakışma olmadan kullanır:

```text
apps/api/afet360_api/
├── science/                    # Ortak bilimsel çekirdek (KORUNUR — SourceRevision, Provenance, Observation, Alerts)
├── operational/                # Ortak iş kuyruğu, ProviderHttpClient, mevcut Phase 2D earthquake pilotu (KORUNUR)
└── earthquake/                 # Aday EQ-1+ deprem domain paketi (EQ-0'da yalnızca tasarım)
    ├── acquisition/            # FDSN (USGS, EMSC, ISC) ve lisans kapılı AFAD/GEM adaptörleri
    ├── catalogue/              # Normalize sağlayıcı kayıtları, revizyonlar, filtreleme ve sorgulama
    ├── reconciliation/         # Çok kaynaklı eşleştirme, belirsizlik kuyruğu ve CanonicalEvent üretimi
    ├── completeness/           # MAXC, GFT, MBS, zamansal/mekânsal Mc(x,t) ve bootstrap CI
    ├── seismicity/             # MFD, Gutenberg–Richter (Aki–Utsu MLE), derinlik, hız ve inter-event analizi
    ├── clustering/             # DBSCAN, HDBSCAN, ST-DBSCAN, Zaliapin–Ben-Zion, KDE, Moran's I
    ├── aftershock/             # Ana şok-artçı ayrımı, declustering, Modified Omori–Utsu, Båth, ETAS
    ├── faults/                 # GEM GAF-DB (CC BY-SA 4.0) / izinli MTA aktif fay geometrileri ve mesafe analizi
    ├── hazard/                 # TDTH / ESHM20 referans katman metadata'sı, GMM senaryo (Akkar vd. 2014)
    ├── evaluation/             # CSEP tarzı kronolojik doğrulama, baseline kıyası, bilimsel kabul metrikleri
    └── routes.py               # Salt okunur /api/v1/earthquakes/* genişletilmiş API projeksiyonları (EQ-7)
```

---

## 3. Aday Veritabanı Migration Planı (EQ-0'da Uygulanmaz)

Mevcut migration zinciri `0010_terrain_raster_foundation` üzerindedir. Deprem fazlarında eklenecek append-only tablolar (her biri `science.reject_mutation()` immutable tetikleyicisi ve `afet360_app` yalnız `SELECT` yetkisiyle):

1. **`0011_earthquake_multi_source_catalog` (`EQ-1`):** `science.earthquake_provider_records` (USGS/EMSC/ISC/izinli AFAD sağlayıcı kayıtları, tam belirsizlik/kalite alanları, `depth_fixed`, `source_revision_id` + `provenance_id` bileşik FK) ve `operational.earthquake_acquisition_runs` (sayfalı tarihsel edinim manifesti ve SHA-256). Mevcut `operational.earthquake_revisions` (Phase 2D) bozulmadan korunur.
2. **`0012_earthquake_reconciliation` (`EQ-2`):** `science.canonical_earthquake_events`, `science.earthquake_reconciliation_links` (`MATCHED`, `AMBIGUOUS_REVIEW_REQUIRED`, `UNMATCHED`, `protocol_version`, `delta_t_s`, `delta_km`, `delta_mag`).
3. **`0013_earthquake_active_faults` (`EQ-3`):** `science.active_fault_datasets`, `science.active_fault_segments` (`geometry(MultiLineString, 4326)` + GiST, `slip_type`, `dip`, `rake`, `slip_rate_mm_yr`, `license_ref`, `geological_source_version`).
4. **`0014_earthquake_analytics_artifacts` (`EQ-4`–`EQ-6`):** `science.earthquake_completeness_runs`, `science.earthquake_seismicity_summaries`, `science.earthquake_clusters`, `science.earthquake_aftershock_analyses`, `science.earthquake_hazard_layers` (tümü sürüm, parametre hash'i, `provenance_id`, belirsizlik ve `limitations[]` taşır).

---

## 4. Aday API Sözleşmeleri (Salt Okunur — EQ-0'da Geliştirilmez)

Mevcut `/api/v1/earthquakes/*` standardı (UTC ISO 8601, WGS84 lon/lat, `limit<=100`, `offset<=10000`, `422`/`404`/`503`, `as_of_eligible`, `official_warning=false`) korunarak aşağıdaki aday uçlar `EQ-7` için önerilir:

| Aday Uç Nokta | Durum | Kapsam ve Zorunlu Bilimsel Metadata |
| --- | --- | --- |
| `GET /api/v1/earthquakes/status` | Mevcut (Korunur) | Sağlayıcı durumu, kayıt sayıları, `automatic_collection_enabled=false`, hak kapıları. |
| `GET /api/v1/earthquakes/sources` | Mevcut (Korunur) | Sağlayıcı hazırlık, lisans ve adaptör sürümleri. |
| `GET /api/v1/earthquakes/events` | Mevcut → Genişletilir | Katalog listesi (`mode=provider\|canonical`, zaman, bbox, $M$ aralığı, `magnitude_type`, `review_status`, `format=json\|geojson`). |
| `GET /api/v1/earthquakes/events/{event_id}` | Mevcut → Genişletilir | Tek olay detayı, belirsizlik alanları, bağlı sağlayıcı kayıtları, `depth_fixed` uyarısı. |
| `GET /api/v1/earthquakes/events/{event_id}/revisions` | Mevcut (Korunur) | Olayın tüm immutable revizyon geçmişi ve `provenance_id`. |
| `GET /api/v1/earthquakes/analytics/seismicity-summary` | Aday (`EQ-7`) | Seçilen AOI, dönem ve $M \ge M_c$ için olay sayısı, hız, $a$/$b$ MLE + bootstrap CI, magnitüd türü kırılımı. |
| `GET /api/v1/earthquakes/analytics/magnitude-distribution` | Aday (`EQ-7`) | Magnitüd türüne göre katmanlı artımlı ve kümülatif MFD verisi + $M_c$ eşik çizgisi. |
| `GET /api/v1/earthquakes/analytics/depth-distribution` | Aday (`EQ-7`) | Derinlik dağılımı (sabit derinlikli ve `null` kayıtlar ayrı sayaçlarla raporlanır). |
| `GET /api/v1/earthquakes/analytics/completeness` | Aday (`EQ-7`) | MAXC, GFT ve MBS $M_c(t)$ / $M_c(x)$ sonuçları ve bootstrap belirsizlik bantları. |
| `GET /api/v1/earthquakes/faults` | Aday (`EQ-7`) | İzinli aktif fay geometrileri (GeoJSON, `license_ref`, `attribution`, `geological_source_version`). |
| `GET /api/v1/earthquakes/analytics/clusters` | Aday (`EQ-7`) | ST-DBSCAN / HDBSCAN / Zaliapin–Ben-Zion küme özetleri + "nedensellik/tahmin kanıtı değildir" sınırlama etiketi. |
| `GET /api/v1/earthquakes/analytics/aftershocks/{event_id}` | Aday (`EQ-7`) | Modified Omori–Utsu ($K, c, p$), Båth ve koşullu ETAS araştırma çıktıları + belirsizlik zarfı. |
| `GET /api/v1/earthquakes/hazard/layers` | Aday (`EQ-7`) | Resmî/referans tehlike katmanı metadata'sı (TDTH/ESHM20 geri dönüş periyodu, $V_{S30}$ varsayımı, `hazard_not_risk=true`). |
| `GET /api/v1/earthquakes/methodology` | Aday (`EQ-7`) | Aktif bilimsel yöntem sürümleri, formüller, DOI referansları ve epistemolojik sınırlar. |
| `GET /api/v1/earthquakes/readiness` | Aday (`EQ-7`) | Veri tamlığı, lisans durumu, uzlaştırma kalitesi ve modül bazlı araştırma hazırlık kapısı. |
