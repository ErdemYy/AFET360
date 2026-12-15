# AFET360 — FL-3 Model Kartı (`MODEL_NOT_TRAINED`)

**Model Durumu:** **`MODEL_NOT_TRAINED`**  
**Tarih:** 14 Aralık 2026  
**Ajan:** Google Antigravity  

---

- **Eğitilen Model Sayısı:** `0`
- **Gerekçe:** FL-3 veri yeterlilik kapılarından (`FL3-ADEQ-01..05`) hiçbiri karşılanmadı (`63 < 300` gerçek olay, `0` doğrulanmış negatif etiket, `%0` `EXACT_POLYGON`, `%0` çapraz-kaynak doğrulama, `NOT_ACQUIRED` hidrometeorolojik değişkenler).
- **Sahte Metrik / Tahmin Politikası:** Bu kartta hiçbir eğitim/test skoru, AUC, F1, olasılık veya gerçek zamanlı tahmin iddiası bulunmaz.
- **Aktif Çıktılar:** Yalnızca `DESCRIPTIVE_SPATIOTEMPORAL_ANALYSIS` ve `EXPLORATORY_CLUSTERING` (`HAVERSINE_DBSCAN`).


---

> [!IMPORTANT]
> **FL-3R Güncellemesi (2026-12-15):** Model durumu **`MODEL_NOT_TRAINED`**; `63` kayıt bağımsız olay değil kaynak kaydıdır (`canonical_event_count = NULL`, `UNRESOLVED_MANUAL_REVIEW`), `EXACT_POINT = 0`, `APPROXIMATE_POINT = 2`, `COARSE_REGION = 61`, nokta kümelemesi `CLUSTERING_NOT_RUN`.
