# AFET360 — DROUGHT-6 Hidrolojik Kuraklık, Kar Depolama ve Yeraltı Suyu API Sözleşmesi

- **Faz:** `DROUGHT-6` (`REVIEW_REQUIRED_WITH_LIMITATIONS`)
- **Önek:** `/api/v1/drought/hydrological`
- **Toplam Kuraklık GET Uç Noktası (OpenAPI Ölçümü):** **`126`** (`104` önceki + `22` yeni DROUGHT-6; `0` yazma uç noktası)
- **Migration Revizyonu:** `dr_0007_hydrological_drought` (`down_revision = dr_0006_vegetation_stress`, 14 additive tablo, 0 `BYTEA`).
- **Yeni 22 Salt Okunur GET Uç Noktası:** `/sources`, `/coverage`, `/runoff/timeseries`, `/runoff/climatology`, `/runoff/anomalies`, `/sri/baselines`, `/sri/timeseries`, `/streamflow/points`, `/streamflow/timeseries`, `/ssi`, `/snow/swe`, `/snow/cover`, `/snow/drought`, `/surface-water`, `/tws`, `/groundwater/readiness`, `/episodes`, `/provinces`, `/basins`, `/propagation`, `/data-quality`, `/map/layers`.
- **Değişmez Sınırlar:** `CONNECTED_EMPTY`, HTTP `503` (DB yok), `official_hydrological_drought_declaration=false`, `reservoir_operation_forecast_active=false`, `groundwater_prediction_active=false`, `MODEL_NOT_TRAINED`.
