# AFET360 — Sayısal Hava Tahmini (NWP), Ensemble ve Strict As-Of Mimarisi (MET-0)

**Durum:** Operasyonel araştırma tahmini `INACTIVE` · Ensemble hattı `NOT_IMPLEMENTED_PLANNED_MET_8` · Strict as-of backtesting `BLOCKED_PENDING_VERIFIED_ARCHIVE_PROVENANCE`.  
**Kod Karşılığı:** `apps/api/afet360_api/meteorology/contracts.py` (`ForecastTemporalEnvelope`, `EnsembleSummaryContract`) ve `capabilities.py` (`GET /api/v1/meteorology/forecast-status`).

---

## 1. Aday NWP ve Ensemble Ürünleri

| Model / Ürün | Çözünürlük | Üye Sayısı | Döngü | Ufuk | Lisans | MET-0 Durumu |
| --- | --- | --- | --- | --- | --- | --- |
| NOAA GFS 0.25° (AWS NODD) | `0,25°` | 1 (deterministik) | 00/06/12/18Z | 384 sa | U.S. Public Domain | `METADATA_PROBED_ACCESS_VERIFIED` |
| NOAA GEFS v12 (AWS NODD) | `0,25°` / `0,50°` | 31 (1 kontrol + 30 perturbed) | 00/06/12/18Z | 384 sa | U.S. Public Domain | `DOC_VERIFIED_NOT_INGESTED` |
| ECMWF IFS / ENS Open Data | `0,1°` / `0,25°` | 1 + 51 (ENS) | 00/06/12/18Z | 240–360 sa | `CC BY 4.0` | `TLS_OR_ACCESS_BLOCKED` (yerel SSL zinciri; AWS mirror MET-8'de test edilecek) |
| DWD ICON Global (Open-Meteo) | `~13 km` | 1 | 6 saatlik | 7,5 gün | CC BY 4.0 (ücretsiz API ticari dışı) | Phase 2B Muğla pilotu (`/api/v1/weather/*`), `as_of_eligible=False` |

---

## 2. Zorunlu 7 Zaman Alanı ve Strict As-Of Kuralı

`ForecastTemporalEnvelope` her tahmin kaydında 7 zaman/sürüm alanını ayırır:
1. `model_initialization_time` (Koşu başlangıç zamanı, UTC)
2. `forecast_issue_time` (Sağlayıcı ihraç zamanı, `>= model_initialization_time`)
3. `publication_time` (Kanıtlı yayın/erişilebilirlik zamanı, `>= forecast_issue_time`)
4. `valid_time` (Geçerlilik zamanı, `>= model_initialization_time`)
5. `lead_time_hours` (`valid_time - model_initialization_time`)
6. `retrieved_at` (AFET360'ın veriyi indirdiği UTC anı — asla `publication_time` yerine geçmez)
7. `revision_version` (Model/ürün revizyonu)

**Strict As-Of Değişmezleri:**
- **ERA5 / ERA5-Land yasağı:** `DataOrigin.REANALYSIS` kayıtları geçmişte yayımlanmış tahmin olarak **asla** kullanılamaz (`as_of_eligible=True` Pydantic tarafından reddedilir).
- **Kanıt şartı:** Yalnız `VERIFIED_SOURCE_METADATA` veya `VERIFIED_ARCHIVE_METADATA` kanıtı ve dolu `publication_time` taşıyan `DataOrigin.FORECAST` kayıtları `as_of_eligible=True` olabilir.
- **Canlı endpoint yasağı:** Güncel Open-Meteo Forecast API geçmiş tahmin arşivi yerine geçmez.

---

## 3. Ensemble Sözleşmesi ve Beceri Metrikleri (MET-8 / MET-9)

`EnsembleSummaryContract` şu alanları zorunlu kılar: `member_count`, `control_member_id`, `perturbed_member_count`, `ensemble_mean`, `ensemble_spread`, `quantiles`, `threshold_value`, `threshold_exceedance_fraction`, `calibration_status`, `calibrated_probability`, `forecast_lead_hours`, `availability_evidence`.

- **Kalibrasyon Kilidi:** Ham `threshold_exceedance_fraction` değeri `calibration_status == CALIBRATED` olmadıkça `calibrated_probability` olarak sunulamaz.
- **Planlanan Doğrulama Metrikleri (MET-9):** Sürekli değişkenler için `MAE`, `RMSE`, `Bias`; olasılıksal tahminler için `Brier Score`, `CRPS` (Gneiting & Raftery, 2007), `Reliability Diagram`; ikili ekstrem olaylar için `POD`, `FAR`, `CSI`; mekânsal yağış alanları için ölçek-seçici `Fractions Skill Score (FSS)` (Roberts & Lean, 2008).
