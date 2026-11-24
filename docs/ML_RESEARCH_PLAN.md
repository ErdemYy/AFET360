# Makine öğrenmesi ve akademik araştırma planı

**Soru** Muğla'da meteorolojik koşullar ve önceden erişilebilir coğrafi göstergeler, 24/48/72 saatlik yeni VIIRS yangın tespit kümelerini mevsimsel ve yangın hava tehlikesi baseline'larından daha iyi öngörebilir mi?

Tahmin birimi günlük ihraç anı × yaklaşık 10 km nominal pilot grid hücresi × ayrı ufuk. Grid boyutu yaklaşık bir başlangıç ayarıdır. Etkili çözünürlük NWP ve etiketlerce sınırlandırılır. `[t,t+24h)`, `[t,t+48h)` ve `[t,t+72h)` pencereleri ayrı raporlanır. Pozitif etiket, önceden tanımlı kalite filtresini geçen yeni VIIRS kümesidir. Eşleştirme mesafesi ve devam eden yangını ayıklama süresi ilk eğitimden önce kayda alınır. Bulut, geçiş yokluğu, yetersiz gözlem veya kapsama belirsizliği etiketin eksik kalmasına yol açar. Güvenilir negatif örnek için gözlem fırsatı gereklidir. Yangın dışı sabit sıcaklık kaynakları ve aynı olayın çoklu sensör tespiti denetlenir.

NWP sıcaklık, nem, yağış ve rüzgâr ana girdidir. Uygunluk halinde eğim, örtü ve toprak nemi eklenir. Veri dönemi FIRMS standart arşivi, aynı ihraç anında erişilebilir NWP koşuları ve gözlem kapsamasının kesişiminden belirlenir. Reanaliz ile yapılan geriye dönük ilişki analizi ayrı deney olarak raporlanır. Operasyon benzeri ölçümler ihraç anında yayımlanmış koşu ve gerçek yayın gecikmesi kanıtı ister. Uygun arşiv yoksa ileriye dönük toplama yapılır ve ilgili sonuç INSUFFICIENT_DATA kalır.

En yeni iki uygun tam sezon kilitli zamansal test, onlardan önceki uygun sezon kalibrasyon/validasyon ve daha eski sezonlar eğitim adayıdır. Ayrıca coğrafi blok ve tamponla ayrı mekânsal test yapılır. Aynı yangın kümesi split sınırını geçmez. Ufuk çakışmaları için purge süresi en az 72 saat, daha uzun özellik/etiket bağımlılığı varsa artırılır. Ölçekleyici, imputasyon, örnek ağırlığı ve hiperparametre eğitim fold'larında öğrenilir. Test prevalansı korunur, gelecekte yayımlanan revizyon veya raster kullanılmaz.

Olasılık için validasyonda Platt/logistic veya yeterli örnekte isotonic kalibrasyon. Karşılaştırma PR-AUC ve Brier odaklıdır. Alan ve zaman bloklu paired bootstrap ile güven aralığı, eşik başına hata ve alt bölge/ufuk davranışı raporlanır. Model açıklamasında logistic katsayı, permütasyon veya SHAP kullanılır. Korelasyonlu özellikler, etiket yanlılığı ve açıklamanın nedensel anlam taşımadığı belirtilir. Dengesizlikte ağırlıklı öğrenme ve geçerli negatif örnekleme değerlendirilir.

## Kayıt şablonları

- **Dataset card** `dataset_id, version, owners, licence_refs, source_versions, area, grid_id, period, data_kind, label_definition, coverage_mask, missingness, known_biases, splits, intended_use, prohibited_use`.
- **Model card** `model_id, version, artifact_digest, target, baseline_refs, dataset_version, intended_use, exclusions, metrics_by_horizon, calibration, uncertainty, limitations, approver`.
- **Reproducibility manifest** `run_id, git_revision, environment_lock_digest, dependency_versions, seed, split_digest, input_snapshot_digests, feature_code_version, fit_configuration, resource_profile, output_digests`. Komut, süre ve makine profili tamamlanan koşuda ölçülür.

Plan kayıtları [hipotezler](research/HYPOTHESES.md), [deneyler](research/EXPERIMENTS.md), [baseline'lar](research/BASELINES.md) ve [kabul metrikleri](research/ACCEPTANCE_METRICS.md). Mekânsal/zamansal ayrım ve tespit hedefi için [Roberts ve ark.](https://florianhartig.github.io/publications/roberts2017cross/), [Schroeder ve ark.](https://doi.org/10.1016/j.rse.2013.12.008).

## Phase 1A-R deney ayrıntıları

Araştırma [1A-R hipotezleri](research/RESEARCH_HYPOTHESES.md) ve [EXP-001–016](research/EXPERIMENT_PROTOCOL.md) numaralandırmasını kullanır. 24/48/72 kümülatif tespit hedefi ve 5/10 km duyarlılığı [veri seti planında](research/DATASET_STRATEGY.md). Tahmin zamanı kanıtı [as-of protokolünde](research/FORECAST_TIME_INTEGRITY.md). ERA5/ERA5-Land ve doğrulanamayan hindcast yalnız retrospective şeritte kalır. NWP/coverage yetersizse ileriye dönük kanıt toplanır, bilimsel eşikler aday kalır.
