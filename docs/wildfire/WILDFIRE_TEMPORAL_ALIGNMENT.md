# AFET360 — Zamansal Hizalama ve Tahmin Örneği Sözleşmesi (`WILDFIRE_TEMPORAL_ALIGNMENT`)

- **Kaynak Modüller:** `contracts.py`, `labeling.py`, `leakage.py`

## 1. Aday Örnek Yapısı (`TrainingSampleCandidate`)

Her örnek `(grid_id, cell_id, forecast_issue_time, horizon)` dörtlüsüyle deterministik tanımlanır:
- `feature_history_end <= forecast_issue_time` (zorunlu Pydantic doğrulaması)
- `outcome_start == forecast_issue_time`
- `outcome_end == forecast_issue_time + timedelta(hours=horizon)` (`24`, `48`, `72` saat)
- `forecast_valid_time` ile yarı-açık `[outcome_start, outcome_end)` aralığı ayrı kavramlardır.
- Çakışan outcome pencereleri nedeniyle aynı `TargetClusterRecord` birden fazla ardışık örneğe düşebilir; split sızıntı kontrolü `cluster_id` düzeyinde yürütülür.

## 2. Geçmiş Termal Özellikler

- Yalnızca `observed_at < forecast_issue_time` tespitleri kullanılır.
- `viirs_days_since_last_eligible_obs`, gerçek "yangın çıkmadığı süre" değil, "son uygun uydu gözleminden geçen süre"dir.
- Geçmiş uydu gözlem kapsamı bilinmiyorsa özellik `None` (`MissingReason.NO_OBSERVATION_OPPORTUNITY`) olur.
