# AFET360 — WF-4D-PREP Olay Düzeyinde (Event-Level) Değerlendirme

## 1. Hücre-Gün Metriklerinin Sınırı

Hücre-gün tabanlı `recall` ve `precision`, uzun süren veya birden fazla `10 km` primary / `5 km` sensitivity hücresine yayılan tek bir büyük yangın kümesini onlarca kez sayarak başarıyı şişirebilir. Bu yanlılığı önlemek için `evaluate_event_level` (`uncertainty.py`) tüm pozitif gözlemleri **`TargetClusterRecord` benzersiz olay kümeleri** üzerinden tekilleştirir.

## 2. Küme-Tekilleştirilmiş Yakalama (Cluster Detection Recall)

- Değerlendirme kümesindeki her pozitif örneğin bağlı olduğu `target_cluster_ids` toplanarak benzersiz hedef küme evreni (`unique_target_clusters`) oluşturulur.
- Eşik üstü ($p \ge \tau$) herhangi bir uyarı örneği bir hedef kümenin `cluster_id`'si ile örtüştüğünde o küme **yalnızca bir kez** yakalanmış (`detected_clusters`) sayılır.
- **Matematiksel değişmez:** `detected_clusters <= unique_target_clusters` ve `detected_clusters + missed_clusters == unique_target_clusters`.
- Aynı kümeye düşen birden fazla uyarı örneği `duplicate_alerts_collapsed` sayacında açıkça raporlanır.

## 3. Uyarı Epizodu Hassasiyeti (Alert Episode Precision)

- Eşik üstü tahmin örnekleri (`alert_sample_count`), aynı hücre ve ardışık/örtüşen zaman penceresi politikasına göre (`episode_grouping_policy`) uyarı epizotlarına gruplanır.
- En az bir hedef kümeyle örtüşen epizotlar `matched_alert_episode_count`, hiçbir hedef kümeyle örtüşmeyen epizotlar `unmatched_alert_episode_count` olarak sayılır:
  $$\text{Event Episode Precision} = \frac{\text{matched\_alert\_episode\_count}}{\text{matched\_alert\_episode\_count} + \text{unmatched\_alert\_episode\_count}}$$

## 4. Öncül Süre (Lead-Time) Özeti ve Bilimsel Sınırlar

- Yakalanan her hedef küme için en erken eşleşen tahminin `issue_time` değeri ile kümenin `first_observed_at` zamanı arasındaki fark saat cinsinden hesaplanır (`lead_time_hours_min`, `lead_time_hours_median`, `lead_time_hours_max`).
- Her `EventLevelEvaluationResult` kaydı şu iki bilimsel sınır bayrağını sabit `False` taşır:
  - `operational_early_warning_claim = False` (operasyonel erken uyarı sistemi iddiası değildir),
  - `independent_fire_event_claim = False` (termal anomali kümesi, doğrulanmış bağımsız resmî yangın tutanağı ile birebir özdeşleştirilemez).
