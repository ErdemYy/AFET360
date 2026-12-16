# AFET360 — MET-3 Kabul Matrisi (`REVIEW_REQUIRED_WITH_LIMITATIONS`)

| Kapı | Durum | Kanıt |
| :--- | :--- | :--- |
| MET-2R PR #21 Exact-Head CI | **PASS** | HEAD `2b219cedb2b6f1449958df75d6e0144e8f22f951`, CI `49803320926` SUCCESS |
| CDS Smoke Test (`10.24381/cds.4991cf48`) | **PARTIAL** | `smoke_tmax_2024_07.nc` (`27.686 B`) PASS; `tmin` ECMWF protection queue >5 dk |
| 59 İstasyon Genişletilmiş GHCN-Daily | **PASS** | 59/59 istasyon (`71,76 MiB`), WMO-No.1203 `9/177`, AFET360 `0/177` |
| 35 Yıllık Ulusal ERA5 Çekimi | **PARTIAL / BLOCKED** | Altyapı + checkpoint/resume hazır; toplu CDS kuyruğu tamamlanmadı |
| ETCCDI 15 İndeks & Sızıntı Engeli | **PASS** | Sentetik sayısal doğrulama + gerçek 2024 GHCN örnekleri |
| `met_0003_climatology_extremes` & 13 API | **PASS** | 9 tablo, 50 toplam endpoint, `afet360_app` SELECT-only |
| Frontend (`apps/web/`) Değişikliği | **PASS (0)** | `git diff --stat -- apps/web/` boş |
| Graphify Tek-Graf Politikası | **NOT_RUN** | Ortak kökte kabul sonrası güncellenecek |
| Bilimsel Sınırlar | **PASS** | `MODEL_NOT_TRAINED`, `baseline_frozen=false`, `provisional=true` |
