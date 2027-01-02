# AFET360 — MODEL-03D-ACQ-01: Kabul Matrisi

- **Tarih:** 1 Ocak 2027
- **Durum:** **`SMOKE_VERIFIED_NATIONAL_PAUSED_BUDGET_GATE`** · `FL-P1..P4` **`OPERATIONAL_BLOCKED`** · `NOT_CALIBRATED` · `forecast_active=false` · `official_warning=false` · `validated_inundation_prediction=false`

| # | Gereksinim | Kanıt | Durum |
| :-: | --- | --- | :-: |
| 1 | `.ewdsapirc` ile bağımsız 0 B EWDS yetkilendirme & şema doğrulaması | `HTTP 200` auth & catalogue; `.cdsapirc` ve ERA5 `run-loop` dokunulmadı; anahtar sızıntısı `0` | **PASS** |
| 2 | Gerçek `version_5_0` şema & tarih aralığı doğrulaması | `1980–2025` (`46` tam yıl, `has_1979=False`), `timespan=["time_mean"]`, değişken `avg_dis` | **PASS** |
| 3 | `<= 10 MiB` pilot smoke indirimi & tam NetCDF QA | `smoke_2024_07.zip` (`2,0247 MiB`), Request `271d2f49-...`, `qa_passed=True`, `0` negatif, `m**3 s**-1` | **PASS** |
| 4 | Bütçe aşımı dürüstlük kapısı (sessiz kapsam küçültme yok) | 46 yıl = `~1.097,37 MiB > 300 MiB`; ulusal indirme durduruldu, 3 seçenek kullanıcıya sunuldu | **PASS (Approval Gate)** |
| 5 | GloFAS v4 vs v5 karşılaştırması & sürüm ayrımı | `2024-07` `4` pilotta v5 drenaj ağı kayması kanıtlandı; v4/v5 karıştırılmadı | **PASS** |
| 6 | ERA5'ten bağımsız dayanıklı altyapı & PowerShell komutları | `ewds_glofas_acquisition.py` + `flood_glofas_ewds_acquisition.py` (`status`, `smoke`, `run-loop`, `resume`, `stop`) | **PASS** |
| 7 | `WF-P1R` gerçek Kaggle sonucu envanter kaydı | `wf-p1r-20270101T152426Z-48e16fb2` kullanıcı raporu olarak işlendi (yeni eğitim yok) | **PASS** |
| 8 | Sınırlar & Kalite Kapıları | `0` frontend / `0` migration / `0 B` VIIRS-DEM-GFS / `LightGBM` engelli / `ruff`, `mypy`, `pytest`, Exact-Head CI | **PASS** |
