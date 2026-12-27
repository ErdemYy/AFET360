# AFET360 — AVALANCHE-8 Kabul Kapıları Matrisi (A01–A20)

**Tarih:** 27 Aralık 2026 · **Revizyon:** `av8.model_verification.v1` · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

| Kapı | Kriter | Durum | Gerçek Kanıt |
| --- | --- | --- | --- |
| **A01** | AV-7R kritik kapıları PASS | **PASS** | PR #51 HEAD `041cf57c`, Exact-Head Full CI `52125958201` **19/19 PASS** |
| **A02** | Bilimsel literatür ve yöntem registry | **PASS** | `10` doğrulanmış literatür kaydı + Türkiye aktarılabilirlik sınırları |
| **A03** | 11 gerçek olay etiket yeterliliği denetimi | **PASS** | `11` bağımsız olay / `13` kaynak kaydı; görev uygunluğu: `0` mekânsal, `6` zamansal, `2` met, `0` runout, `5` etki |
| **A04** | Verified negative label koruması | **PASS** | `0` doğrulanmış negatif -> `INSUFFICIENT_VERIFIED_NEGATIVE_LABELS`; sahte dengeleme yasak |
| **A05** | Strict-as-of zaman sözleşmesi | **PASS** | 9 zaman alanlı `AvalancheStrictAsOfEnvelope`; ERA5-Land `RETROSPECTIVE_RESEARCH_ONLY` |
| **A06** | Kronolojik leakage testleri | **PASS** | Kış sezonu split + 14g embargo + olay grubu sızıntı ve rolling-window örtüşme testleri PASS |
| **A07** | Mekânsal leakage testleri | **PASS** | Leave-mountain-massif-out / region / spatial-block CV testleri PASS |
| **A08** | Baseline yöntemlerin doğru sınıflandırılması | **PASS** | `7` baseline kayıtlı, tümü `fit_permitted=false`, `av4r_score_is_event_probability=false` |
| **A09** | PRA doğrulama metrikleri | **PASS** | Sentetik IoU/Dice testi PASS; gerçek veride `NOT_VALIDATED_NO_OBSERVED_RELEASE_POLYGONS` (`NULL`) |
| **A10** | Runout doğrulama metrikleri | **PASS** | Sentetik footprint testi PASS; gerçek veride `NOT_VALIDATED_NO_OBSERVED_FOOTPRINTS` (`NULL`) |
| **A11** | Meteorolojik gözlem desteği denetimi | **PASS** | `18` epizot / `4.320` saat / `26` bağlı vs `6` serili hücre / `379` PRA ayrımı korundu |
| **A12** | Deterministik ve kategorik metrik QA | **PASS** | MAE/RMSE/Bias ve TP..ETS birim testleri + sıfır payda/boş örnekte `NULL` PASS |
| **A13** | Olasılıksal metrik QA | **PASS** | Brier/BSS/LogLoss/ROC-AUC/PR-AUC/Reliability/Calibration testleri PASS; gerçek veride `PROBABILISTIC_VERIFICATION_NOT_AVAILABLE` |
| **A14** | Belirsizlik ve bağımsız örnek muhasebesi | **PASS** | Cluster/season/spatial-block bootstrap %95 GA + `<10` grupta `INSUFFICIENT_INDEPENDENT_SAMPLES` (`NULL`) |
| **A15** | Kalibrasyon hazırlığı | **PASS** | `7` yöntem kayıtlı, genel statü `NOT_CALIBRATED` korundu |
| **A16** | Model hazırlık matrisi | **PASS** | `6` ürün × `12` boyut matrisi (tek birleşik yüzde yasak) |
| **A17** | Prospective capture planı | **PASS** | `9` canlı veri kategorisi sözleşmesi (`live_downloader_active=false`) |
| **A18** | Migration ve API doğrulaması | **PASS** | `av_0009_model_verification` (`104` tablo, `0 BYTEA`, SELECT-only) + `138` salt okunur GET API (`+16`) |
| **A19** | Kaynak bütçesi ve güvenlik | **PASS** | `0 B <= 30 MiB` transfer, `0 B` DEM, `37,2 KiB <= 1 GiB` disk, Peak RSS `74,03 MiB`, `apps/web/` = `0`, Graphify `NOT_RUN` |
| **A20** | Exact-head Full CI 19/19 PASS | **PENDING_PUSH** | AV-8 Draft PR push sonrası exact-head CI ile doğrulanacak |
