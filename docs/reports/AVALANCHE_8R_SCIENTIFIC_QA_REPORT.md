# AFET360 — AVALANCHE-8R Bilimsel QA Özet Raporu (`AVALANCHE_8R_SCIENTIFIC_QA_REPORT`)

**Tarih:** 27 Aralık 2026 · **Branch / PR:** `antigravity/avalanche-av8-model-verification` (PR #52 additive commit) · **Yöntem Sürümü:** `av8r.model_verification.v2`  
**Genel Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` · **Değişmez Statüler:** `MODEL_NOT_TRAINED` · `NOT_MODEL_READY` · `NOT_CALIBRATED` · `forecast_active=false` · `official_avalanche_warning=false`

## 1. Kapsam ve Amaç

AV-8R, AVALANCHE-8 model doğrulama hazırlık motorundaki (`apps/api/afet360_api/avalanche/verification_engine.py`) ve veri hattındaki (`scripts/avalanche_av8_pipeline.py`) 14 bilimsel/sayısal/provenance sertleştirme alanını (R01–R16) gidermek için yürütülmüştür. Gerçek model eğitimi, canlı tahmin, otomatik uyarı veya `apps/web/` değişikliği yapılmamıştır (`0 B` dış transfer, `0` yeni üretim bağımlılığı).

## 2. Temel Bilimsel Düzeltmeler Özeti

| Alan | AV-8 (`v1`) Sorunu | AV-8R (`v2`) Sertleştirmesi |
| --- | --- | --- |
| Tarihsel Etiket Bütünlüğü (R01) | `VERIFIED_PEER_REVIEWED` eşleşmiyordu; bare `fatalities`/`documented_impacts_json` veya `has_verified_polygon_geometry=True` tek başına geçebiliyordu. | Bağımsız olay kimliği, kaynak provenance, kanıtlı olay statüsü (`10 VERIFIED_AVALANCHE_EVENT`, `1 UNVERIFIED_CANDIDATE`), geometri rolü + doğrulama statüsü + WKT/SHA-256 ve yapısal doğrulanmış etki (`5/11`) ayrı zorunlu kılındı. |
| Doğrulanmış Negatif Etiket (R02) | Yalnız kayıt sayısı ve yöntem/boolean denetleniyordu. | Benzersiz `record_id`, UTC zaman/süre, alan kimliği/km², kaynak provenance, algılama kapasitesi, `missing_observation_flag=False` ve bağımsız grup kimlikleri zorunlu kılındı; `30` negatif / `50` pozitif eşiği `AFET360_CANDIDATE_RESEARCH_GATE_NOT_UNIVERSAL_STANDARD` olarak işaretlendi. |
| Strict-as-of (R03) | Naive timestamp, boş vintage ID, eksik `revision_available_time_utc`, `init > cutoff`, `obs > cutoff` ve sabit örnek zamanlar vardı. | Tüm 9 alan UTC timezone-aware olarak zorunlu kılındı; kaynak türüne göre zorunlu alanlar + `target_valid_time_utc` vs predictor cutoff ayrımı eklendi; AV-5R'deki 4 gerçek CDS revizyonu sabit tarih uydurulmadan denetlendi (`RETROSPECTIVE_RESEARCH_ONLY`). |
| Kronolojik Embargo & Mekânsal Leakage (R04–R05) | `embargo_days` yalnız metadata idi; mekânsal split yalnız record ID ayrıklığına bakıyordu. | Gerçek UTC zaman damgaları üzerinde train\|val ve val\|test sınırlarında kayıt bazlı embargo purge eklendi; eksik group ID, farklı gruplarda aynı olay, çakışan blok, ortak DEM/meteo desteği ve WGS84 jeodezik buffer purge zorunlu kılındı. |
| Deterministik/Kategorik/Olasılıksal Metrikler (R06–R10) | `bool()` dönüşümü `-1`/`2` değerlerini pozitif yapıyordu; `TP=0, FP+FN>0` iken `F1=NULL` oluyordu; olasılıklar sessizce kırpılıyordu; PR sıraya bağımlıydı; BSS held-out taban oranı kullanıyordu; OLS lojistik kalibrasyonla karıştırılıyordu. | Yalnız `{0, 1}` tamsayı kabulü, `2TP/(2TP+FP+FN)` ile geçerli `F1=0.0`, `[0,1]` dışı olasılık reddi, skor-gruplu sıradan bağımsız `average_precision` + `pr_auc_trapezoidal`, dondurulmuş eğitim referanssız `BSS=NULL`, `probability_scale_ols_*` vs `logistic_calibration_*=NULL` ayrımı eklendi. |
| PRA/Runout Eksik & Sansürlü Geometri (R11) | Eksik tahmin artifact'ı `IoU=0.0` üretiyordu; sınır sansürlü endpoint doğrudan karşılaştırılıyordu. | 6 ayrı veri/geometri durumu tanımlandı (`PREDICTED_ARTIFACT_MISSING` -> `NULL`, `VALID_EMPTY_PREDICTION_GEOMETRY` -> `0.0`); `boundary_censored=True` iken endpoint ve along-track hatası `NULL` (`CENSORED_ENDPOINT_NOT_DIRECTLY_COMPARABLE`) döndürülür. |
| Cluster Bootstrap QA (R12) | Farklı grup büyüklüklerinde pooled vs eşit ağırlıklı ortalama ayrımı yoktu; non-finite girdi denetimi eksikti. | `POOLED_SAMPLE_MEAN` vs `EQUAL_WEIGHT_GROUP_MEAN` ayrımı, non-finite/boş grup reddi, `valid_replicates_count` muhasebesi ve aday eşik yönetişimi eklendi. |
| Gerçek Artifact & Dış Manifest SHA-256 (R13–R14) | Pipeline'da `18/4320/26/6/379/643` sabit yazılmıştı ve özet dosyası hash sonrası yeniden yazılıyordu. | Tüm sayılar SHA-256 doğrulamalı AV-2R/AV-5R/AV-6R V2/AV-7R V2 artifact'larından dinamik türetildi; V1 korundu; V2 özet tek seferde yazılıp nihai SHA-256 dış `av8r_v2_manifest.json` içine kaydedildi. |

## 3. Gerçek Koşu ve Doğrulama Özeti

- **Dış transfer:** `0 B` (`<= 10 MiB`), **Yeni disk:** `57.354 B` (`56,01 KiB <= 512 MiB`), **Peak OS RSS:** `75,51 MiB` (`<= 2.048 MiB`), **Süre:** `0,062 s`.
- **Determinizm (2 bağımsız koşu):** `PASS` (`scientific_payload_sha256 = eef8a0df07724c3a5bcb128d1eea4f5ca0b5b234095405f00e892e8bc68318ed`, `summary_file_sha256 = ac9289d9f6dc6f9a3d35bfcde22b20f2e69f51f0cba41a35ba74d06d9874eabf`).
- **Yazılım Testleri (Bilimsel Doğrulama Değildir):** `tests/avalanche/` `99/99 PASS`, `ruff = 0`, `mypy = 0`, `138/138` salt okunur GET API korundu.
