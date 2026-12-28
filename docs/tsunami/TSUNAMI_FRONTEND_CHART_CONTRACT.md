# AFET360 — Tsunami Grafik ve Görselleştirme Sözleşmesi (`TSUNAMI_FRONTEND_CHART_CONTRACT.md`)

1. **Tarihsel Zaman Çizelgesi (`/history/atlas-summary`, `/history/events`):** BCE/CE ayrımı ve 7 kayıt sınıfı (`VERIFIED` vs `PROBABLE`/`QUESTIONABLE`/`INVALID`) ayrı seri olarak çizilir.
2. **Kapsama Karşılaştırma Grafiği (`/national-coverage`):** `raster_envelope_coverage` ile `valid_marine_pixel_coverage (< 0 m)` asla aynı çubukta karıştırılmaz; iç illerde `NULL` boş bırakılır.
3. **Okada/Kajiura & LSWE Pilot Grafikleri (`/source-mechanisms/deformation-runs`, `/propagation/virtual-gauges`):** `NP1` ve `NP2` ayrı senaryo olarak gösterilir; "Koşullu Araştırma — Tahmin Değildir" alt başlığı zorunludur.
4. **Deniz Seviyesi & Sinyal Replay (`/sea-level/observations`, `/monitoring/signal-replay`):** Negatif dalga çekilmesi (`y < 0`) ekseni asla `0`'dan kırpılmaz.
5. **Doğrulama & ML Hazırlık (`/verification/metrics`, `/verification/ml-readiness`):** `NULL` olan `runup_error`, `wave_height_rmse`, `IoU` metrikleri için sahte grafik **üretilmez**.
