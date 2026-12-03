# AFET360 — Deprem API Uç Noktası Envanteri (EQ-7)

Bu envanter canlı FastAPI OpenAPI çıktısından (`docs/earthquake/contracts/earthquake_openapi_eq7.json`) makine-doğrulamalı olarak çıkarılmıştır.

- **Toplam deprem API uç noktası:** `63` (tümü salt-okunur `GET`)
- **EQ-7R Canlı izole PostGIS tam kapsam doğrulaması:** **`63/63` test edildi** (`61` `PASS_200` + `2` `EXPECTED_EMPTY_PHASE2D_404` [`/events/{event_id}`, `/events/{event_id}/revisions`], `0` hata, `0` eksik şablon)
- **Snapshot-farkındalı sorgu desteği:** `/canonical-events`, `/reconciliation/runs`, `/reconciliation/ambiguous-queue`, `/analytics/runs`, `/clustering/runs`, `/aftershocks/sequences` uçları `snapshot_label` (`eq2-aegean-v1`, `eq4-mugla-offshore-lowmag-v1`, `eq4-mugla-offshore-lowmag-v2`) ile doğrulandı.
- **OpenAPI benzersiz `operationId` denetimi:** `63/63 PASS`
- **EQ-BE1 Geriye Dönük Uyumluluk Notu:** Mevcut `63` salt-okunur GET uç noktası değiştirilmeden korundu (yeni uç nokta veya DB migrasyonu gerekmedi). Kurtarılan kalıcı kayıtlar (`3` analiz, `3` kümelendirme, `5` dizi, `5` holdout, `3` GMM, `1` ESHM20 dataset, `2` PGA eğri tanımı) canlı `127.0.0.1:18087` üzerinde `15–32 ms` yanıt süreleriyle doğrulandı.

## 1. Faz 2D Korunan Temel Uç Noktalar (5)

| # | Yöntem | Yol | Açıklama |
| --- | --- | --- | --- |
| 1 | `GET` | `/api/v1/earthquakes/status` | Operasyonel modül durumu |
| 2 | `GET` | `/api/v1/earthquakes/sources` | Kaynak kataloğu özeti |
| 3 | `GET` | `/api/v1/earthquakes/events` | Faz 2D temel olay listesi |
| 4 | `GET` | `/api/v1/earthquakes/events/{event_id}` | Faz 2D olay detayı |
| 5 | `GET` | `/api/v1/earthquakes/events/{event_id}/revisions` | Faz 2D olay revizyonları |

## 2. EQ-1 Sağlayıcı ve AOI Temeli (6)

| # | Yöntem | Yol | Açıklama |
| --- | --- | --- | --- |
| 6 | `GET` | `/api/v1/earthquakes/providers/readiness` | Sağlayıcı lisans/erişim hazırlık matrisi |
| 7 | `GET` | `/api/v1/earthquakes/aois` | Araştırma AOI tanımları (Ege, Muğla Açıkları) |
| 8 | `GET` | `/api/v1/earthquakes/provider-events` | Sağlayıcı ham olay kayıtları (sayfalı) |
| 9 | `GET` | `/api/v1/earthquakes/provider-events/{provider}/{provider_event_id}` | Tek sağlayıcı olay detayı |
| 10 | `GET` | `/api/v1/earthquakes/provider-events/{provider}/{provider_event_id}/provenance` | Sağlayıcı kaynak/köken izi |
| 11 | `GET` | `/api/v1/earthquakes/provider-events/{provider}/{provider_event_id}/revisions` | Sağlayıcı sürüm geçmişi |

## 3. EQ-2 Tarihsel Katalog ve Uzlaştırma (8)

| # | Yöntem | Yol | Açıklama |
| --- | --- | --- | --- |
| 12 | `GET` | `/api/v1/earthquakes/historical/readiness` | Tarihsel edinim hazırlık durumu |
| 13 | `GET` | `/api/v1/earthquakes/historical/snapshots` | Dondurulmuş katalog snapshot listesi |
| 14 | `GET` | `/api/v1/earthquakes/canonical-events` | Kanonik deprem kataloğu (zaman/bbox/M filtreli) |
| 15 | `GET` | `/api/v1/earthquakes/canonical-events/{canonical_event_id}` | Kanonik olay detayı |
| 16 | `GET` | `/api/v1/earthquakes/canonical-events/{canonical_event_id}/providers` | Olayın bağlı sağlayıcı kayıtları |
| 17 | `GET` | `/api/v1/earthquakes/reconciliation/runs` | Uzlaştırma çalıştırma özetleri |
| 18 | `GET` | `/api/v1/earthquakes/reconciliation/evidence` | Eşleştirme kanıt kayıtları |
| 19 | `GET` | `/api/v1/earthquakes/reconciliation/ambiguous-queue` | Belirsiz eşleşme inceleme kuyruğu |

## 4. EQ-3 Aktif Faylar ve 2B Yüzey Yakınlığı (7)

| # | Yöntem | Yol | Açıklama |
| --- | --- | --- | --- |
| 20 | `GET` | `/api/v1/earthquakes/faults/readiness` | Fay kaynağı lisans kapıları (GEM açık, MTA kapalı) |
| 21 | `GET` | `/api/v1/earthquakes/faults/datasets` | Aktif fay veri seti sürümleri |
| 22 | `GET` | `/api/v1/earthquakes/faults/segments` | Aktif fay segment listesi |
| 23 | `GET` | `/api/v1/earthquakes/faults/segments/{segment_id}` | Tek fay segment detayı ve belirsizlikleri |
| 24 | `GET` | `/api/v1/earthquakes/faults/segments/{segment_id}/provenance` | Segment DOI/lisans/revizyon kökeni |
| 25 | `GET` | `/api/v1/earthquakes/faults/geojson` | Sınırlı (`<=500` özellik, `<=2 MiB`) GeoJSON FeatureCollection |
| 26 | `GET` | `/api/v1/earthquakes/canonical-events/{canonical_event_id}/fault-proximity` | 2B WGS84 yüzey izi mesafesi (nedensellik değil) |

## 5. EQ-4 Katalog Tamlığı (Mc), Gutenberg–Richter ve Sismisite (11)

| # | Yöntem | Yol | Açıklama |
| --- | --- | --- | --- |
| 27 | `GET` | `/api/v1/earthquakes/analytics/readiness` | Analitik modül hazırlık durumu |
| 28 | `GET` | `/api/v1/earthquakes/analytics/runs` | Sismisite analiz çalıştırmaları |
| 29 | `GET` | `/api/v1/earthquakes/analytics/cohorts` | Homojen büyüklük kohortları |
| 30 | `GET` | `/api/v1/earthquakes/analytics/magnitude-frequency` | Büyüklük–frekans dağılımı (MFD) |
| 31 | `GET` | `/api/v1/earthquakes/analytics/completeness` | Mc tahminleri (MAXC, MBS, GFT) |
| 32 | `GET` | `/api/v1/earthquakes/analytics/completeness/spatial` | Mekânsal Mc ızgarası |
| 33 | `GET` | `/api/v1/earthquakes/analytics/completeness/temporal` | Zamansal Mc pencere değişimi |
| 34 | `GET` | `/api/v1/earthquakes/analytics/gutenberg-richter` | Aki–Utsu ve Tinti–Mulargia ayrık MLE b-değeri |
| 35 | `GET` | `/api/v1/earthquakes/analytics/depth-distribution` | Derinlik dağılımı ve sabit derinlik bayrakları |
| 36 | `GET` | `/api/v1/earthquakes/analytics/seismicity-rate` | Zaman serisi sismisite hızı |
| 37 | `GET` | `/api/v1/earthquakes/analytics/inter-event-time` | Olaylar arası süre dağılımı |

## 6. EQ-5 Mekânsal-Zamansal Kümelendirme ve Yoğunluk (11)

| # | Yöntem | Yol | Açıklama |
| --- | --- | --- | --- |
| 38 | `GET` | `/api/v1/earthquakes/clustering/readiness` | Kümelendirme hazırlık ve algoritma sınırları |
| 39 | `GET` | `/api/v1/earthquakes/clustering/runs` | DBSCAN, HDBSCAN ve ST-DBSCAN çalıştırmaları |
| 40 | `GET` | `/api/v1/earthquakes/clustering/runs/{run_id}` | Çalıştırma parametreleri ve `approximation_status` |
| 41 | `GET` | `/api/v1/earthquakes/clustering/clusters` | Tespit edilen kümeler |
| 42 | `GET` | `/api/v1/earthquakes/clustering/clusters/{cluster_id}` | Küme özeti |
| 43 | `GET` | `/api/v1/earthquakes/clustering/clusters/{cluster_id}/members` | Sayfalı küme üyeleri |
| 44 | `GET` | `/api/v1/earthquakes/clustering/geojson` | Küme merkezleri GeoJSON |
| 45 | `GET` | `/api/v1/earthquakes/clustering/stability` | ARI/AMI kararlılık sonuçları |
| 46 | `GET` | `/api/v1/earthquakes/clustering/density` | Eşit-alanlı jeodezik KDE (`events/km²/year`) |
| 47 | `GET` | `/api/v1/earthquakes/clustering/spatial-autocorrelation` | Global Moran's I sonuçları |
| 48 | `GET` | `/api/v1/earthquakes/clustering/fault-association` | Fay–küme mekânsal yakınlık testi (`EQ-H3`) |

## 7. EQ-6 Artçı Modelleme, Araştırma Modelleri ve Sismik Tehlike (14)

| # | Yöntem | Yol | Açıklama |
| --- | --- | --- | --- |
| 49 | `GET` | `/api/v1/earthquakes/aftershocks/readiness` | Artçı modelleme hazırlık durumu |
| 50 | `GET` | `/api/v1/earthquakes/aftershocks/sequences` | Referans ana şok–artçı dizileri |
| 51 | `GET` | `/api/v1/earthquakes/aftershocks/sequences/{sequence_id}` | Tek dizi detayı |
| 52 | `GET` | `/api/v1/earthquakes/aftershocks/declustering` | Gardner–Knopoff ve Zaliapin–Ben-Zion sonuçları |
| 53 | `GET` | `/api/v1/earthquakes/aftershocks/omori` | Modified Omori–Utsu MLE sonuçları |
| 54 | `GET` | `/api/v1/earthquakes/aftershocks/bath-law` | Betimsel Båth yasası sonuçları |
| 55 | `GET` | `/api/v1/earthquakes/research-models/poisson` | Poisson taban modeli |
| 56 | `GET` | `/api/v1/earthquakes/research-models/etas` | Zamansal ETAS araştırma sonuçları |
| 57 | `GET` | `/api/v1/earthquakes/research-models/evaluations` | Kronolojik koşullu tek-adım değerlendirmeler |
| 58 | `GET` | `/api/v1/earthquakes/hazard/readiness` | Sismik tehlike hazırlık ve bloklu kaynaklar |
| 59 | `GET` | `/api/v1/earthquakes/hazard/datasets` | ESHM20 DOI metadata kayıtları |
| 60 | `GET` | `/api/v1/earthquakes/hazard/curves` | Tehlike eğrisi metadata kayıtları (`METADATA_ONLY`) |
| 61 | `GET` | `/api/v1/earthquakes/hazard/ground-motion-scenarios` | Akkar–Sandıkkaya–Bommer (2014) referans kaya senaryoları |
| 62 | `GET` | `/api/v1/earthquakes/hazard/methodology` | Kavramsal sınırlar ve yöntem sürümleri |

## 8. EQ-7 Makine-Okunur Yetenek Matrisi (1)

| # | Yöntem | Yol | Açıklama |
| --- | --- | --- | --- |
| 63 | `GET` | `/api/v1/earthquakes/capabilities` | 23 yetenek durumu, 9 kaynak kapısı ve zorunlu TR/EN uyarı metinleri |
