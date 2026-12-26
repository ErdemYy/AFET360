# AFET360 — Codex Frontend Handoff (DR-FE-01): Türkiye Ulusal Kuraklık Araştırma Modülü

Kullanıcı [PR #44](https://github.com/ErdemYy/AFET360/pull/44) kapsamındaki 12 ekranı görsel olarak inceledi ve kabul etti. Görsel durum **`USER_VISUAL_ACCEPTED`**, bilimsel ve teknik durum **`REVIEW_REQUIRED_WITH_LIMITATIONS`**. Görsel kabul sürümü `bc3edd54e2915ad757201b6be1c660c1644a6cc1` · [Full CI 51949309713](https://github.com/ErdemYy/AFET360/actions/runs/51949309713) `SUCCESS`.

Altı varsayılan API sorgusu 503 döndürüyor. İl geometrisi ve raster sunulmuyor. Temiz kurulumda uygulama rolünün 10 uydu ve bitki tablosunda SELECT izni eksik. İzin yalnızca geçici önizleme veritabanında verildi. Dolu gerçek PostGIS verisiyle doğrulama, bilimsel doğrulama ve Graphify `NOT_RUN`.

Deprem, Sel, Heyelan, Meteoroloji ve Kuraklık sonraki afet arayüzleri için [bağlayıcı ortak tasarım referanslarıdır](../FRONTEND_DESIGN_SYSTEM.md). [API matrisi](../reports/DR_FE_01_API_PARITY_MATRIX.md) teknik sınırlamaları ayrıntılandırır.

- **API Tabanı:** `/api/v1/drought/*` altında **`190`** salt okunur GET endpoint (`0` yazma endpoint'i).
- **Hardcoded Veri Yasağı:** API boş (`CONNECTED_EMPTY`) veya kapalı (`503`) iken raporlardaki eski sayılar asla sabit kodlanmayacaktır.
- **Zorunlu Bilimsel Uyarılar:** Resmî kuraklık ilanı, operasyonel flash drought uyarısı, ürün/ekonomik zarar tahmini ve canlı forecast aktif değildir (`false`).
