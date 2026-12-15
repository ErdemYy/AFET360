# AFET360 — LS-0R Güvenlik Tabanı Kurtarma ve Bilimsel Sözleşme QA Raporu

**Tarih:** 15 Aralık 2026 · **Dal:** `antigravity/landslide-ls0-foundation` (PR #14) · **Önceki HEAD:** `fa1e57a97c3087efcb1f9d04a7b9ad9986d6f375` (CI `49590112932`: `17/19 PASS`, `2 FAIL`)

## 1. Güvenlik Tabanı Kurtarma (Kullanıcı Onaylı Minimum 3 Dosya)

1. **`pnpm-workspace.yaml` & `pnpm-lock.yaml` (`pnpm-audit` 4 → 0 advisory):**
   - Onaylı kapsam-daraltmalı 2 override eklendi: `'cross-spawn@>=7.0.0 <7.1.1': '^7.1.1'` (`GHSA-ghv9-86vm-4v8m`, `GHSA-m6qr-m48x-3xhh`, `GHSA-w3gc-668g-rf8f`) ve `'minimatch@>=11.0.6 <=11.0.9': '^11.0.10'` (`GHSA-3924-r96c-gp9w`).
   - `package.json` ve `apps/web/` kaynak kodlarına **0 değişiklik** yapıldı.
   - `pnpm install --frozen-lockfile` (`PASS`) ve `pnpm audit --json` (**`0` advisory, `0` critical/high/moderate/low**) doğrulandı.
2. **`scripts/quality_security.py` (`gitleaks` 138 miras false-positive → 0):**
   - CI `49590112932` `results.json` incelendi: 138 bulgunun tamamı `mode=git`, `rule=generic-api-key` olup gerçek secret sayısı **`0`** ve Heyelan dosyalarındaki bulgu sayısı **`0`**dır.
   - Git geçmişi taraması (`--log-opts=--all`) kapatılmadan ve geniş dizin/dosya exclusion eklenmeden, PR #10 (`7cfd30b`) ile uyumlu satır-içeriği ve SHA-256 doğrulamalı `verified_false_positive_finding()` uygulandı.

## 2. LS-0R Bilimsel Sözleşme Sertleştirmeleri

- **`CanonicalLandslideEvent` & `LandslideSourceRecord` (`apps/api/afet360_api/landslide/contracts.py`):**
  - `occurrence_date_precision != UNKNOWN` iken `occurrence_date_utc` **zorunlu** kılındı.
  - `occurrence_date_precision == UNKNOWN` iken `occurrence_date_utc` **`None`** zorunluluğu korundu.
  - Kaba tarih hassasiyetlerinde (`EXACT_DATE`, `MONTH`, `YEAR`, `DECADE_OR_PERIOD`, `UNKNOWN`) `is_exact_timestamp=True` yasaklandı; `occurrence_window_start_utc < occurrence_window_end_utc` aralık doğrulaması eklendi.
  - `EXACT_FOOTPRINT` yalnız boolean (`has_footprint_polygon`) ile değil, doğrulanmış 64-hex `geometry_sha256` özetiyle zorunlu kılındı.
  - `deduplication_method` ve `source_record_count_equals_event_count=False` ile kaynak kayıt sayısının kanonik olay sayısıyla karıştırılması engellendi.
- **Zenodo Envanter Doğrulaması (`source_registry.py`):**
  - `15017591` (Çömert et al. 2025): `Version.1`, `10.5281/zenodo.15017591`, Concept `10.5281/zenodo.15017590`, **`cc-by-4.0`**, `5.677.777 B` (`5,41 MiB`) → LS-2 öncelikli açık kaynak.
  - `18532071` (`v2.0.0`, `34,39 MiB`) & `17662343` (`v1.0.0`, `19,78 MiB`) (Görüm et al. 2026): Zenodo API `license: null` → fail-closed **`LICENSE_REVIEW_REQUIRED`**, `production_ingestion_eligible=False` korundu.
- **Pilot Puanlama Formülü (`geography.py`):** `compute_pilot_weighted_score()` ağırlıkları (`0,25 / 0,15 × 5`) koda ve testlere bağlandı.
- **PR #13 Checkpoint Uzlaştırması:** Flood PR #13 güncel kabul checkpoint'i `77f5d85378033de4301f37698abc9d542a2d1814` (CI `49587862180 SUCCESS`) olarak güncellendi.
