# İleriye dönük bilimsel doğrulama

Phase 4H planı. Aday model, ufuk, feature snapshot, etiket algoritması, eşik, planlanan ihraç saatleri ve release öncesi gözlem dönemi kilitlenir. Yeterli bağımsız kümeye ulaşmadan model başarısı ilan edilmez. Araştırma uyarıları resmî karar kanalıyla karıştırılmaz.

Yalnız eklemeli `prediction_id` bir `model_hash, feature_registry_version, dataset_lineage, input_snapshot_hash, forecast_issue_time, model_inference_time, valid_from, valid_to, horizon, region/grid, prediction, uncertainty, data_quality, disposition` zarfı taşır. Kalibrasyon sürümü ve reason codes eklenir. Tahmin verilemeyen her önceden planlanmış issue da `ABSTAINED/NOT_RUN` olarak kayda girer; coverage evreni sonradan daralmaz.

Girdi snapshot ve kayıt SHA-256 ayrı denetim manifestinde. Sonradan fark edilen hata için append-only `supersedes_id` ve gerekçe. Orijinal kayıt görünür ve dönem analizi ilk yayına göre. Gözlemler olgunlaşınca `outcome_id, prediction_id, label_version, observation_state, first_acquisition, coverage` ayrı tabloda eşleştirilir. Model/kurallar değişirse yeni cohort ve ayrı skor. Dokunulmamış ara dönem ve son dönem raporları planlanır; skor görerek trial boyunca eşik ayarlanmaz.

[Replay ayrımı](HISTORICAL_REPLAY_PROTOCOL.md) · [Metrikler](EVALUATION_METRICS.md) · [Model laboratuvarı kayıtları](REPRODUCIBILITY_STANDARD.md)
