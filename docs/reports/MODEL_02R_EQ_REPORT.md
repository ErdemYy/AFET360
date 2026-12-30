# AFET360 — MODEL-02R-EQ: Gerçek Deprem Araştırma Modelleri (EQ-P1/P2) ve WF-P1 Eğitim Sonuç Kaydı

- **Tarih:** 30 Aralık 2026
- **Ajan:** Google Antigravity
- **Dal / PR:** `antigravity/model02-multihazard-kaggle-training` (PR #74 · mevcut `AFET360-Model-02` worktree'si)
- **Bilimsel & Operasyonel Sınırlar:** `forecast_active=false` · `official_warning=false` · `calibration_status=NOT_CALIBRATED` · `as_of_eligible=false` · `deterministic_earthquake_prediction=false` · `lightgbm_blocked=true` · `raw_viirs_redownload=0 B` · `new_bulk_acquisition_bytes=0 B` · `apps/web/=0` · `migration=0` · `main_merge=0` · Bulut aktarımı (Google Drive / Kaggle): **`CLOUD_TRANSFER_BLOCKED_LOCAL_RESEARCH_ONLY`** · EQ-P1/P2 Çalışma Ortamı: **Yerel CPU (`COMPLETED_RESEARCH_RUN`)**.

---

## 1. WF-P1 Gerçek Kaggle Eğitim Sonucu Kaydı (Muğla Pilot AOI)

Gerçek Kaggle oturumunda tamamlanan WF-P1 modeli bilimsel araştırma artifact'ı olarak kaydedilmiş ve korunmuştur; operasyonel yeterlilik iddia edilmez ve WF-P1 / DR-P1 eğitimleri yeniden başlatılmamıştır.

| Alan | Değer |
| --- | --- |
| **Run ID** | `wf-p1-20261230T131038Z-33e26050` |
| **Lifecycle Status** | `TRAINED_RESEARCH` |
| **Kapsam** | Muğla pilot AOI (`TR-48` — ulusal Türkiye genellemesi yasak) |
| **Seçilen Algoritma** | `Random Forest` (`random_forest`) |
| **Baseline Beat** | `true` |
| **ROC-AUC** | `0.7734459527` |
| **PR-AUC (Test)** | `0.0142799606` |
| **Spatial Holdout PR-AUC** | `0.0274498924` |
| **Recall** | `0.1951219512` |
| **Precision** | `0.0271186441` |
| **F1** | `0.0476190476` |
| **Brier Score** | `0.0312867590` |
| **ECE** | `0.1360290866` |
| **Event-Level Hit Rate** | `0.197183` |
| **Confusion Matrix** | `TP=16`, `FN=66`, `FP=574`, `TN=27244` |
| **Model Artifact SHA-256** | `e778c50ea8e1f45ca07db21c5d5964bf94e66f30bceb906271ac976fc22e238d` |
| **CPU Eğitim Süresi** | `25.837` saniye |
| **Toplam Kaggle Oturumu** | `158.7` saniye |
| **Kalibrasyon** | `NOT_CALIBRATED` |
| **Bellek Ölçümü Notu** | Kaydedilen `Peak RSS=0` değeri **gerçek bellek ölçümü olarak kabul edilmez** (eski hardcoded `0.0` yer tutucusu). Bu görevde `engine.py` içine gerçek OS bellek ölçümü (`measure_peak_rss_mib()`) eklendi. |
| **Operasyonel Bayraklar** | `forecast_active=false`, `official_warning=false` |

### Gelecekteki WF İyileştirme Planı (Mevcut Test Seti İzole Korunur)

> **Kritik Kural:** Mevcut `WF-DATASET-R3` test seti hiçbir koşulda hiperparametre veya karar eşiği optimizasyonu için kullanılmayacaktır.

1. **Sınıf Dengesizliği:** Aşırı dengesizlik (`595` pozitif / `156.835` geçerli negatif; testte `TP=16, FP=574, Precision=0.0271`) nedeniyle gelecekteki sürümlerde yalnızca eğitim katmanında maliyet-duyarlı kayıp, pozitif-ağırlıklı örnekleme ve olay-grup bazlı katmanlı CV araştırılmalıdır.
2. **Olay Bazlı Değerlendirme:** Hücre-gün PR-AUC (`0.0143`) yanında çok-günlü yangın olayı bazlı yakalama (`event_level_hit_rate=0.1972`) ve yanlış alarm yükü (false alarms per fire season) birincil değerlendirme ölçütü olarak genişletilmelidir.
3. **Olasılık Kalibrasyonu:** Mevcut model `NOT_CALIBRATED` (`ECE=0.1360`) durumundadır; `MODEL-03` aşamasında test setinden tamamen ayrılmış ayrı bir kalibrasyon katmanı üzerinde isotonic / Platt kalibrasyonu ve güvenirlik diyagramları uygulanmalıdır.
4. **Özellik Yeterliliği:** `veg_vci` ve `veg_vhi` sütunlarının boş kalması ile yakıt/bitki nemi göstergelerindeki eksikler (canlı MODIS/Sentinel-2 bitki stresi ve dinamik yakıt katmanı) giderilmelidir.
5. **Operasyonel NWP Eksikleri:** Mevcut özellikler retrospektif ERA5 reanalizine dayanır (`retrospective ERA5 != operational NWP`); ileriye dönük operasyonel tahmin araştırması için arşivlenmiş gerçek NWP başlangıç zamanlı (`forecast_initialized_at`) tahmin serileri gereklidir.

---

## 2. EQ-P1/P2 Gerçek Veri Hazırlığı, Provenance ve Bağımsız SHA-256 Doğrulaması

Mevcut deprem backend modülleri (`apps/api/afet360_api/earthquake/{contracts,reconciliation,seismicity,aftershocks}.py`) ve doğrulanmış yerel arşivler (`AFET360-Earthquake/.local/research/earthquake/`) salt okunur incelendi ve tüm kaynakların streaming SHA-256 değerleri yeniden doğrulandı:

| Doğrulanan Kaynak Arşiv | Boyut (Byte) | Satır / Kanonik Sayı | Bağımsız SHA-256 |
| --- | ---: | ---: | --- |
| `eq2-aegean-v1/provider_records.ndjson` | `24.742.568` | `19.582` sağlayıcı → **`11.026`** kanonik (`eq2.reconcile.v1`) | `77f4fdd507f5a0e0e6751991fb52628af447c4cdda319d5fbf9f3e8b0b5428b9` |
| `eq4-mugla-offshore-lowmag-v1/provider_records.ndjson` | `57.955.370` | `51.086` sağlayıcı → `43.872` kanonik (arşiv) | `817d6c54e4d26bb9f0e0e716662361b169496b4b1bde761e60d7b916678aeb9c` |
| `eq4-mugla-offshore-lowmag-v2/provider_records.ndjson` | `84.635.763` | `72.729` sağlayıcı | `90646b2cf41412f5eba6401bb5e5e32a040b472d0591d760c4df05a2fa5ee4a6` |
| `eq4-mugla-offshore-lowmag-v2/canonical_events.ndjson` | `46.344.960` | **`48.934`** kanonik | `348906de1166d7cb9924bca31da931dd88a76fffa7a567f9117bf98ca4fb23bd` |
| `eq6_scientific_studies_summary.json` | `62.691` | `5` EQ-6 dizi özeti | `6f5b0406850151a38e4fbdd63b6f775a86a35e19b9da0f50de293f08198017f1` |

### Kritik Provenance ve Kapsam Düzeltmesi (Çift Sayım Önleme)

- **103.832 Sayısının Gerçek Kökeni:** Önceki özetlerde raporlanan `103.832` sayısı tekil ulusal bir deprem kataloğu değildir; 3 örtüşen snapshot tablosunun kanonik üyelik toplamıdır (`11.026` Ege `eq2-aegean-v1` + `43.872` Muğla düşük-büyüklük v1 + `48.934` Muğla düşük-büyüklük v2 = **`103.832`**). Coğrafi kapsam Ege Araştırma AOI (`eq-aoi-aegean-v1`, `25.0–31.5°E, 35.0–40.5°N`) ve Muğla Açıkları (`eq-aoi-mugla-offshore-v1`, `26.5–30.2°E, 35.8–38.0°N`) ile sınırlıdır; ulusal 81 il Türkiye kataloğu olarak sunulmaz.
- **15 Artçı Kaydının Gerçek Kökeni:** Veritabanındaki `15` artçı analiz satırı `5` EQ-6 artçı kohortu × `3` analiz bileşeninden (`observed-series`, `stai`, `uncertainty`) oluşur; fiziksel olarak **`4` anaşok** ve EQ-BE1'de çözülen Sisam `70 km` kohortuyla birlikte **`6` doğrulanmış artçı kohortu** mevcuttur (`2017_Bodrum_Kos_M2.0` [`3.187`], `2017_Bodrum_Kos_M3.0` [`465`], `2020_Samos_Izmir_M3.5_R60km` [`184`], `2020_Samos_Izmir_M3.5_R70km_v2` [`186`], `2017_Lesvos_Midilli_M3.5` [`53`], `2019_Denizli_Bozkurt_M3.5` [`7`]).
- **Çift Sayım Engeli & Haklar:** Kompakt paket, `eq2-aegean-v1` (`11.026`) ve `eq4-mugla-offshore-lowmag-v2` (`48.934`) kohortlarını ayrı dizilerde tutar; örtüşen `mugla-v1` dışlanmıştır. ISC kayıtları `LOCAL_RESEARCH_ONLY` politikasına tabidir; `as_of_eligible=false` korunur; büyüklük ölçekleri (`MW_FAMILY`, `ML_FAMILY`, `MB_FAMILY`, `MD_FAMILY`, `MS_FAMILY`) deneysel dönüşüm uygulanmadan ayrı izlenir.

### Kompakt Deprem Veri Paketi — Kaynak Hakları & Bulut Aktarım Denetimi (`CLOUD_TRANSFER_BLOCKED_LOCAL_RESEARCH_ONLY`)

`eq_p1_p2_compact_catalog_v1.npz` paketi içindeki sağlayıcı dağılımı ve `docs/earthquake/EARTHQUAKE_BACKEND_FREEZE.md` (Bölüm 3) ile `apps/api/afet360_api/earthquake/contracts.py` sözleşmeleri üzerinden private Google Drive ve private Kaggle aktarım izinleri denetlendi:

| Sağlayıcı | `eq2-aegean-v1` (`11.026`) | `eq4-mugla-v2` (`48.934`) | Toplam Tercihli Kayıt | Hak / Lisans Durumu | Private Drive / Kaggle Aktarım Kararı |
| --- | ---: | ---: | ---: | --- | --- |
| **USGS NEIC** (`net=us`) | `2.475` (`%22,4`) | `73` (`%0,15`) | `2.548` | `PUBLIC_DOMAIN_USGS_AUTHORED` | Açık kamu malı (tek başına izinli) |
| **EMSC-CSEM** | `2.107` (`%19,1`) | `6.965` (`%14,23`) | `9.072` | `OPEN_CC_BY_4_0` *(toplu aynalama yazılı EMSC izni gerektirir)* | Zorunlu atıf; toplu yeniden dağıtım/aynalama kısıtı nedeniyle temkinli yerel tutum |
| **ISC Bulletin** | **`6.444` (`%58,4`)** | **`41.896` (`%85,62`)** | **`48.340`** | `ACADEMIC_CITATION_REQUIRED` · **`LOCAL_ISOLATED_RESEARCH_ONLY` / `LOCAL_RESEARCH_ONLY`** (`may_persist_isc=False`) | **ENGEL (`CLOUD_TRANSFER_BLOCKED_LOCAL_RESEARCH_ONLY`)** — Üçüncü taraf bulut (private Google Drive / private Kaggle dahil) aktarımı için açık izin yoktur. |

- **Fail-Closed Karar:** Paket `%80,6` oranında (`48.340 / 59.960`) ISC-tercihli kanonik kayıt ve ISC katkılı artçı kohortları içerdiğinden **private Google Drive'a ve private Kaggle'a YÜKLENMEYECEKTİR**. Tüm EQ-P1/P2 bilimsel modelleme çalışması yerel ortamda tamamlanmıştır.
- **Kesin Yerel Yol (Yalnızca Yerel):** `C:/Users/Erdem/Documents/AFET360-Model-02/.local/model02_packages/eq_p1_p2_compact_catalog_v1.npz`
- **Dosya Boyutu:** **`881.012` bayt** (`0,840 MiB`, `allow_pickle=False`)
- **Paket SHA-256:** `f0f10a128392be96bac9bc2daa71195697f9968e7ed7749afeb5d294fef2520d`
- **Manifest Dosyası:** `C:/Users/Erdem/Documents/AFET360-Model-02/.local/model02_packages/eq_p1_p2_compact_catalog_v1_manifest.json`
- **Bulut Yükleme Durumu:** **`BLOCKED_LOCAL_RESEARCH_ONLY` (`0 B` Drive/Kaggle aktarımı)**

---

## 3. EQ-P1 & EQ-P2 Resmi Yerel İstatistiksel Yürütme Sonuçları (`COMPLETED_RESEARCH_RUN`)

`CLOUD_TRANSFER_BLOCKED_LOCAL_RESEARCH_ONLY` kararı uyarınca resmi EQ-P1/P2 çalışması (`ExecutionMode.TRAINING_APPROVED`, `is_test_fixture=False`, `bootstrap_replicates=200`, `random_seed=42`) yerel CPU üzerinde tamamlandı ve kalıcı araştırma artifact'ları `.local/model02_work/` altına kaydedildi:

| Alan | Değer |
| --- | --- |
| **Run ID** | `eq-p1-p2-20261230T140924Z-7172faa3` |
| **Durum / Lifecycle** | `COMPLETED_RESEARCH_RUN` · `TRAINED_RESEARCH` (`STATISTICAL_BASELINE`, ML değildir) |
| **Çalışma Ortamı** | **Yerel CPU (`LOCAL_ONLY_CPU`)** — `0 B` bulut aktarımı, `0 B` yeni indirme |
| **Duvar Süresi (Wall Time)** | **`93.187` saniye** |
| **Gerçek OS Peak RSS** | **`74.941 MiB`** (Windows `GetProcessMemoryInfo` PeakWorkingSetSize) |
| **Baseline Beat (Omori–Utsu vs Poisson Eval LL)** | **`true`** (`-293.616185` vs `-4043.915120`) |
| **Round-Trip Parity** | **`PASS`** (`max_abs_diff = 0.0`, `allow_pickle = false`) |
| **Model Artifact (`eq_p1_p2_statistical_models.npz`) SHA-256** | `9c352e85f24224c3a4a3206560c4c63e21c81ce9c5e7c22ee31105d81b0f9a4e` |
| **Çalışma Raporu (`eq_p1_p2_study_results.json`) SHA-256** | `5c39733e8211e1c52f115e79569d144ca333b491d1fd80ba3988026dcf6d6373` |
| **Manifest (`artifact_manifest.json`) SHA-256** | `4201fcf05a6fe29683e0baf205077b452505f9317fede8f4400b44ac3e3f21cd` |
| **Yerel Artifact Dizini** | `.local/model02_work/models/earthquake/eq-p1-p2-20261230T140924Z-7172faa3/` & `.local/model02_work/experiments/eq-p1-p2-20261230T140924Z-7172faa3/` |
| **Bilimsel & Operasyonel Bayraklar** | `forecast_active=false`, `official_warning=false`, `as_of_eligible=false`, `calibration_status=NOT_CALIBRATED`, `deterministic_earthquake_prediction=false` |

### 3.1 EQ-P1 — İstatistiksel Katalog Araştırması

| Kohort | Toplam Olay | $M_c$ (`GFT-90` / `MAXC` / `MBS`) | $N(M \ge M_c)$ | $b_{\text{Aki-Utsu}}$ | $b_{\text{Tinti-Mulargia}}$ | Shi-Bolt SE | IID Bootstrap %95 GA | Yıllık Blok Bootstrap %95 GA | Mekânsal Hücreler |
| --- | ---: | --- | ---: | ---: | ---: | ---: | --- | --- | --- |
| **`eq2-aegean-v1`** (1970–2026) | `11.026` | `3.4` / `3.7` / `4.4` | `10.452` | `0.982244` | `0.982286` | `0.009107` | `[0.9660, 1.0005]` | `[0.9024, 1.0677]` | `29` yeterli / `12` `INSUFFICIENT_SAMPLE` (`1.0°`) |
| **`eq4-mugla-offshore-lowmag-v2`** (2010–2026) | `48.934` | `2.0` / `2.2` / `2.5` | `48.363` | `0.985626` | `0.985668` | `0.004315` | `[0.9771, 0.9933]` | `[0.8859, 1.1036]` | `36` yeterli / `4` `INSUFFICIENT_SAMPLE` (`0.5°`) |

- Zamansal duyarlılık ağ tamlığının tarihsel iyileşmesini doğrular: Ege'de `1970–1999` (`Mc=4.9`) → `2000–2009` (`Mc=3.6`) → `2010–2026` (`Mc=3.5`); Muğla v2'de `2010–2016` (`Mc=2.9`) → `2017–2026` (`Mc=2.0`).
- Yıllık blok bootstrap güven aralıkları, artçı kümelenmesinin gerçek belirsizliği IID varsayımına göre yaklaşık `~5×` genişlettiğini dürüstçe ortaya koyar.

### 3.2 EQ-P2 — Artçı Deprem İstatistiksel Modellemesi (`[0.1, 30]` Eğitim / `(30, 90]` İleri Değerlendirme)

Model seçimi yalnızca eğitim penceresi AIC'si ve bilimsel geçerlilik (alt-kritik dallanma oranı $n_{\text{branch}} < 1$) üzerinden yapılır; değerlendirme penceresi `(30, 90]` parametre kestirimine veya model seçimine **asla** dahil edilmez.

| Artçı Kohortu | $N_{\text{train}}$ / $N_{\text{eval}}$ | Durum / Seçilen (Train AIC) | Poisson Eval LL | Omori–Utsu Durum & Eval LL (IGPE) | Temporal ETAS Durum & Eval LL |
| --- | ---: | --- | ---: | --- | --- |
| `2017_Bodrum_Kos_M2.0` | `2.562` / `493` | `EVALUATED` / `omori_utsu` | `-2946.949` | `BOUNDARY_SOLUTION` · `-104.321` (`+5.766`) | `CONVERGENCE_FAILED` ($n_{\text{br}}=0.819$) |
| `2017_Bodrum_Kos_M3.0` | `328` / `53` | `EVALUATED` / `temporal_etas` | `-531.251` | `BOUNDARY_SOLUTION` · `-93.617` (`+8.257`) | `VALID_SUBCRITICAL` ($n_{\text{br}}=0.804$) · `-102.118` |
| `2020_Samos_Izmir_M3.5_R60km` | `130` / `14` | `EVALUATED` / `omori_utsu` | `-240.294` | `VALID` ($p=1.609$) · `-41.141` (`+14.225`) | `REJECTED_SUPERCRITICAL` |
| `2020_Samos_Izmir_M3.5_R70km_v2` | `132` / `14` | `EVALUATED` / `omori_utsu` | `-244.094` | `VALID` ($p=1.599$) · `-40.581` (`+14.537`) | `REJECTED_SUPERCRITICAL` |
| `2017_Lesvos_Midilli_M3.5` | `41` / `3` | `EVALUATED` / `omori_utsu` | `-81.327` | `VALID` (`N-test PASS`) · `-13.957` (`+22.457`) | `REJECTED_SUPERCRITICAL` |
| `2019_Denizli_Bozkurt_M3.5` | `5` / `1` | **`INSUFFICIENT_SAMPLE`** | — | Zorla modellenmedi (`train_count=5 < 25`) | Zorla modellenmedi |

- Toplam değerlendirme log-olabilirliği: Homogeneous Poisson `-4043.915` vs Modified Omori–Utsu `-293.616` (baseline beat `PASS`).
- Kesin deprem zamanı, büyüklüğü veya konumu tahmini üretilmez (`deterministic_earthquake_prediction=false`, `official_warning=false`).

---

## 4. Kaggle Notebook ve Dağıtım Artifact'ları

`AFET360_M02_Earthquake_EQP12_Statistical.ipynb` notebook'u Private CPU-only, mevcut 3 Drive Secret (`GDRIVE_CLIENT_ID`, `GDRIVE_CLIENT_SECRET`, `GDRIVE_REFRESH_TOKEN`), varsayılan `EXECUTION_MODE="PRECHECK_ONLY"`, zorunlu SHA-256 doğrulaması, pickle-free `.npz`/`.json` kaydı ve Drive `models/earthquake/{run_id}` + `experiments/earthquake/{run_id}` yüklemesiyle bağlandı:

| Dağıtım Artifact'ı | Boyut (Byte) | SHA-256 |
| --- | ---: | --- |
| `notebooks/model02/afet360_model02_source_bundle.zip` | `70.844` | `f309b5747cbaee2cf56dc700c27f45bc4fc20098b9d0b1d2290bff176dbd74b0` |
| `notebooks/model02/model02_bundle_base64.txt` | `94.462` | `e482a23376ba3eea6222444220ddf54175cdaa97da5d976a374e614b625cdf93` |
| `notebooks/model02/AFET360_M02_Earthquake_EQP12_Statistical.ipynb` | — | `fed903e76a18b5e3b9d19a69da848c61358f52d8c589a48e4c830f9a0ba1f05e` |

---

## 5. Kalite Kapıları ve Test Sonuçları

| Kontrol | Sonuç | Not |
| --- | --- | --- |
| `pytest` (MODEL-02 tüm entegrasyon testleri, yeni `test_model02r_eq_statistical.py` dahil) | **21 PASS, 3 SKIPPED** | Atlanan 3 test yalnızca yerel `.venv`'de `scikit-learn` olmaması nedeniyledir (WF parity; önceki oturumda `sklearn==1.6.1` ile doğrulandı). Tüm EQ-P1/P2 istatistiksel, sıfır-sızıntı, SHA-256, `INSUFFICIENT_SAMPLE`, round-trip ve Peak RSS testleri **PASS**. |
| `ruff check` | **PASS (`0` hata)** | `scripts/afet360_training/`, `scripts/model02_build_*.py`, `tests/integration/test_model02r_eq_statistical.py` |
| `mypy --strict` | **PASS (`0` hata, 16 dosya)** | Tam tip güvenliği |
| Uzak Kaggle EQ-P1/P2 Çalışması | **`BLOCKED_LOCAL_RESEARCH_ONLY` (`NOT_RUN`)** | ISC `LOCAL_ISOLATED_RESEARCH_ONLY` kısıtı nedeniyle Drive/Kaggle'a aktarılmadı; resmi çalışma yerel ortamda (`eq-p1-p2-20261230T140924Z-7172faa3`) tamamlandı. |
| Frontend (`apps/web/`) & Migration | **`0` değişiklik** | Korundu |
