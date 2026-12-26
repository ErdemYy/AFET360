# AFET360 — Codex Frontend Handoff (DR-FE-01): Türkiye Ulusal Kuraklık Araştırma Modülü

- **Devir Statüsü:** `READY_FOR_FRONTEND_IMPLEMENTATION_WITH_LIMITATIONS`
- **Tasarım Sistemi Uyumu:** Earthquake PR #7, Flood PR #13, Landslide PR #25 (`e5b079a6`), Meteorology PR #30 (`6abc1ff6`) ile birebir aynı TR/EN, açık/koyu tema, sidebar, harita, grafik, tablo, filtre ve durum bileşenleri kullanılacaktır.
- **API Tabanı:** `/api/v1/drought/*` altında **`190`** salt okunur GET endpoint (`0` yazma endpoint'i).
- **Hardcoded Veri Yasağı:** API boş (`CONNECTED_EMPTY`) veya kapalı (`503`) iken raporlardaki eski sayılar asla sabit kodlanmayacaktır.
- **Zorunlu Bilimsel Uyarılar:** Resmî kuraklık ilanı, operasyonel flash drought uyarısı, ürün/ekonomik zarar tahmini ve canlı forecast aktif değildir (`false`).
