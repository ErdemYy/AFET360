# AFET360 — DROUGHT-9R Tahmin Vadesi ve Baseline İsimlendirme Raporu

- **Ayrım:** C3S `provider_lead_month` ile istatistiksel `statistical_lag_months` ayrıldı.
- **Model İsimlendirmesi:** Lag korelasyon katsayısı kullanan yöntem `DAMPED_LAG_CORRELATION_PERSISTENCE` olarak doğru adlandırıldı (gerçek fitted AR(1) modeliyle eşitlenmez).
- **Ensemble Lag Notu:** Takvim-ayı stratified empirical ensemble aynı hedef ay için farklı lag'larda özdeş dağılım üretir (`ensemble_invariant_across_lags_note=true`).
