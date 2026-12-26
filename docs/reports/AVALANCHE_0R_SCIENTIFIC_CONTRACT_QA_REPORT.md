# AFET360 — AVALANCHE-0R Bilimsel Sözleşme QA Raporu (`AVALANCHE_0R_SCIENTIFIC_CONTRACT_QA_REPORT`)

**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`  
**Kapsam:** `apps/api/afet360_api/avalanche/contracts.py` (`av0r.contracts.v2`), `apps/api/afet360_api/avalanche/__init__.py`  
**Yeni Dış Transfer:** `0 B` (`<= 10 MiB` AV-0R bütçesi)  
**Frontend Değişikliği (`apps/web/`):** `0`

## 1. Denetim Özeti

AVALANCHE-0 (`46921a8cafa6ffa3b3b29e169e3666fba3098b0a`) temelindeki `CanonicalAvalancheEventContract` ve `evaluate_event_training_eligibility()` fonksiyonları zamansal bütünlük, mekânsal destek ve eğitim etiketi uygunluğu açısından bağımsız olarak denetlenmiş ve tespit edilen boşluklar giderilmiştir.

## 2. Tespit Edilen Boşluklar ve AV-0R Sertleştirmeleri

| Alan | AV-0 Öncesi Açık | AV-0R Düzeltmesi (`av0r.contracts.v2`) |
| --- | --- | --- |
| **Kesin Zaman Desteği** | `EXACT_MINUTE`, `EXACT_HOUR`, `EXACT_DAY` statülerinde `event_time_utc=None` geçebiliyordu. | `EXACT_TIME_PRECISIONS` için gerçek `event_time_utc` zorunlu kılındı. |
| **UTC ve Timezone Normalizasyonu** | Yalnız `tzinfo is None` kontrolü vardı; `utcoffset()` veya UTC'ye normalizasyon yoktu. | `tzinfo is None or utcoffset() is None` reddedilir; tüm aware zaman damgaları açıkça `timezone.utc`'ye normalize edilir. |
| **Kaba Zaman Hassasiyeti** | `MONTH_ONLY`, `YEAR_ONLY`, `SEASON_ONLY` kayıtlarına sahte `event_time_utc` eklenebiliyordu. | `MONTH_ONLY`/`YEAR_ONLY`/`SEASON_ONLY`/`UNKNOWN` için `event_time_utc=None` zorunlu; gerçek hassasiyet `event_year`, `event_month`, `event_season_label` alanlarıyla korunur. |
| **Poligon Geometri Koruması** | `PATH_POLYGON` / `RELEASE_POLYGON` / `DEPOSIT_POLYGON` yalnız nokta koordinatlarla geçebiliyordu. | Poligon türleri için `has_verified_polygon_geometry=True`, `geometry_wkt_or_uri` ve 64-hex `geometry_sha256` zorunlu kılındı. |
| **Konum Türü Ayrımı** | `POINT_RELEASE` ile `POINT_IMPACT`, `ROAD_CORRIDOR_SEGMENT`, `SETTLEMENT_CENTROID` ayrımı eğitim kapısında yoktu. | Hedef probleme (`RELEASE_ZONE_SUSCEPTIBILITY`, `DYNAMIC_HAZARD_TIMING`, `IMPACT_EXPOSURE_RUNOUT`) özel mekânsal destek kapısı eklendi; yerleşim/yol/il/etki noktası başlangıç alanı eğitimine giremez. |
| **Validator / Fonksiyon Eşitliği** | Model validator yalnız `evidence_status` ve `is_synthetic` kontrol ediyordu; `evaluate_event_training_eligibility()` ile uyumsuzdu. | Model validator doğrudan `evaluate_event_training_eligibility()` çağırır; 7 boyut (`non_synthetic`, `source_record`, `license`, `evidence`, `temporal`, `spatial`, `target_variable`) ayrı ayrı denetlenir. |
| **Değişmez Durum Bayrakları** | `is_calibrated_probability` ve `background_downloader_active` açıkça tanımlı değildi. | `IMMUTABLE_AVALANCHE_STATUS` içine `is_calibrated_probability=False` ve `background_downloader_active=False` eklendi. |

## 3. Bilimsel Sınırlar

- Kayıt yokluğu hiçbir zaman negatif çığ etiketi olarak kullanılmaz (`absence_of_record_is_negative_sample: Literal[False] = False`).
- Sentetik kayıtlar, doğrulanmamış raporlar ve eğitim lisansı temizlenmemiş kaynaklar (`source_license_cleared_for_training=False`) eğitim setine giremez.
- `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `official_avalanche_warning=false`, `operational_avalanche_forecast=false`, `forecast_active=false` korunur.
