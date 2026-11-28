# AFET360 — Gerçek Orman Yangını Deneylerine Geçiş ve Entegrasyon Handoff Planı (`WF-4B/4C/4D-PREP -> Phase 4B/4C/4D`)

> [!IMPORTANT]
> Bu belge, izole `AFET360-WildfireML` hazırlık altyapısının (WF-4B-PREP, WF-4C-PREP, WF-4D-PREP) gelecekte kullanıcı açıkça onayladığında **gerçek Phase 4B / 4C / 4D** deneylerine hangi sırayla ve hangi bilimsel kapılarla bağlanacağını tanımlar.
> **Şu an itibarıyla gerçek Phase 4B `NOT_STARTED`, gerçek model eğitimi `0`, gerçek model değerlendirmesi `0`, gerçek negatif eğitim etiketi `0`, gerçek araştırma tahmini `0` olarak korunmaktadır.**

## 1. Mevcut Gerçek Bilimsel Araştırma Readiness Engelleri

`scripts/wildfire_evaluation_prep.py inspect-readiness` çıktısına göre gerçek deneylerin başlatılmasını engelleyen açık bilimsel kapılar şunlardır:

1. **Phase 4A veri ediniminin tamamlanmamış olması (`IN_PROGRESS / REVIEW_REQUIRED`):** 31 paketlik ana arşiv edinimi ana `AFET360` worktree içinde ayrı süreç olarak yürütülmektedir.
2. **Negatif etiket gözlem kapsamı kanıtı (Observation Coverage Proof) eksikliği:** FIRMS/MODIS/VIIRS uydu geçiş geometrisi, bulut örtüsü ve no-opportunity maskeleri olmadan tespit yokluğu kesin negatif etiket (`OBSERVED_NEGATIVE`) sayılmaz.
3. **Strict as-of tahmin yayın zamanı kanıtı (`INSUFFICIENT_PUBLICATION_EVIDENCE`):** Gerçek NWP (GFS) arşivlerinde `forecast_initialized_at` ve `published_at` alanları sağlanmadan `STRICT_AS_OF_FORECAST_RESEARCH` şeridi kilitlidir (`retrieved_at` asla `published_at` yerine konulamaz).
4. **Hükümsüz/eksik kullanıcı faz onayları:** Gerçek veri seti oluşturma, gerçek etiketleme ve gerçek model eğitimi için açık kullanıcı faz onayı alınmadan kapılar fail-closed kalır.

## 2. Sıralı Entegrasyon ve Geçiş Yolu (Mandatory Sequence)

Gerçek deneylere geçişte aşağıdaki 12 adımlı sıra kesinlikle atlanmadan uygulanmalıdır:

1. **Phase 4A Acquisition Closure:** Ana `AFET360` worktree'de 31 paketlik gerçek bilimsel arşivin tamamlanması, SHA-256 doğrulaması ve kullanıcı kapanış onayı.
2. **Archive Audit & Provenance Verification:** ERA5 / ERA5-Land, GFS, NASA FIRMS VIIRS/MODIS, VNP13A1, DEM ve ESA WorldCover ham arşivlerinin lisans, CRS (`EPSG:4326`/`EPSG:32635`), zaman damgası ve yayın kanıtlarının denetlenmesi.
3. **Staged PR Birleştirme Planı:** `antigravity/wf-4b-prep-dataset-foundation` (PR `#8`) yalnızca kullanıcı incelemesi ve yeşil CI sonrası uygun hedef branch'e alınır; ana acquisition çalışma ağacına bu oturumda merge yapılmaz.
4. **Coverage Proof Verification:** Uydu gözlem kapsama maskelerinin ve bulut/swath kalite katmanlarının üretilip `OutcomeCoverageEvidence` sözleşmesine bağlanması.
5. **Actual Dataset Build Approval (Gerçek Phase 4B Onayı):** Kullanıcı onayıyla `build-real` kapısının açılması, `wf-4b-prep.features.v1` (46 özellik, 11 sızıntı kuralı) ile onaylı Muğla AOI v1 (`EPSG:32635`, `229` adet `10 km` primary ve `813` adet `5 km` sensitivity grid hücresi, `24/48/72` saat ufuk) gerçek veri setinin ve değişmez `DatasetManifest` SHA-256 kaydının oluşturulması.
6. **Actual Label Approval:** Gerçek `POSITIVE` / `OBSERVED_NEGATIVE` / `UNKNOWN` / `INSUFFICIENT_OBSERVATION` dağılımının, küme tekilleştirmesinin (`TargetClusterRecord`) ve prevalans raporunun bağımsız bilimsel denetimi.
7. **Experiment Protocol Pre-Registration:** H1, H2, H3, H5 (ve koşullu H4/H6) için birincil metriklerin, etki büyüklüğü eşiklerinin, çoklu test düzeltmesinin (Holm/FDR) ve 5-bölüm sınır tarihlerinin ön kaydı.
8. **Model Training Approval (Gerçek Phase 4C Onayı):** 5 model ailesinin (`CLIMATOLOGY_BASELINE`, `LOGISTIC_REGRESSION`, `RANDOM_FOREST`, `XGBOOST_CPU`, `LIGHTGBM_CPU`) + gerçek FWI tabanının ayrı ufuklarda (`24h`/`48h`/`72h`) `TRAIN` ve `MODEL_SELECTION_VALIDATION` üzerinde eğitilmesi.
9. **Post-Hoc Calibration & Threshold Lock:** Kalibratörlerin yalnızca gerçek `CALIBRATION`, yöntem ve karar eşiklerinin yalnızca gerçek `THRESHOLD_SELECTION` üzerinde belirlenip SHA-256 ile dondurulması.
10. **Held-Out Test Isolation (`TestFreezeManifest`):** Gerçek `HELD_OUT_TEST` bölümü üzerinde tek-kullanımlık (`single-use`) freeze kilidiyle nihai değerlendirmenin çalıştırılması.
11. **Model Registry & Artifact Security:** Yalnızca güvenli native/JSON formatlarda (sıfır `pickle`), SHA-256 doğrulanmış, yuvarlak-yol (round-trip) eşdeğerliği kanıtlanmış modellerin yerel kayıt defterine işlenmesi.
12. **Scientific Hypothesis Evaluation (Gerçek Phase 4D Raporlaması):** H1–H6 hipotezlerinin ortak paydada eşleştirilmiş blok bootstrap, olay düzeyi ve Risk–Coverage çıktılarıyla tez standardında raporlanması (resmî uyarı ayrımı korunarak).

## 3. Hazırlık Altyapısı → Gerçek Faz Eşleme Tablosu

| Hazırlık Fazı | Üretilen Çekirdek Bileşenler | Gerçek Fazdaki Doğrudan Rolü |
| --- | --- | --- |
| **WF-4B-PREP** (`ACCEPTED/CLOSED`) | 46 özellik kayıt defteri, 11 sızıntı kuralı, 13+1 hazırlık kapısı, kronolojik/mekânsal split + purge | Gerçek Phase 4B özellik mühendisliği ve veri seti üretim omurgası |
| **WF-4C-PREP** (`ACCEPTED/CLOSED`) | 5 güvenli CPU model adaptörü (sıfır `pickle`), `TrainingOnlyPreprocessor`, round-trip parite, izole `.venv` | Gerçek Phase 4C model eğitim ve artefakt güvenlik motoru |
| **WF-4D-PREP** (`REVIEW_REQUIRED`) | 5-bölüm değerlendirme, sklearn-pariteli metrikler, Platt/Isotonic, 5 eşik politikası, eşleştirilmiş blok bootstrap, olay düzeyi, Risk–Coverage, `TestFreezeRegistry` | Gerçek Phase 4D bilimsel değerlendirme, kalibrasyon ve hipotez testi motoru |
