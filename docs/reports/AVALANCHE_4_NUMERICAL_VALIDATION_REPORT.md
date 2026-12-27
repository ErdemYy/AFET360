# AFET360 — AVALANCHE-4 Sayısal ve Algoritmik Doğrulama Raporu

**Tarih:** 27 Aralık 2026 · **Test Paketi:** `tests/avalanche/test_av4_release_susceptibility.py` (`54/54` avalanche pytest PASS)

## 1. Sentetik Fixture Doğrulama Matrisi

Sentetik test dizileri **yalnızca birim test fixture'ıdır**; gerçek Türkiye çığ tahmin doğruluğu olarak sunulmaz.

| Test Senaryosu | Doğrulanan Davranış | Durum |
| --- | --- | --- |
| Flat terrain & smooth tilted plane | VRM = `0.0`, sınır pikselleri `NaN` | `PASS` |
| Rough checkerboard aspects (`45°`) | VRM `> 0.25` (TRI'den bağımsız 3B normal saçılımı) | `PASS` |
| Convex dome vs Concave bowl | Positive Openness (`>90°` vs `<90°`) & Winstral Sx (`<0°` vs `>0°`) | `PASS` |
| Known slope (`0..75°` + `NaN`) | İkili `28°–55°` ve bulanık trapez tam analitik eşleşme | `PASS` |
| Invalid fuzzy parameters | `ValidationError` ile fail-closed red | `PASS` |
| Nodata gap / Missing forest / Missing snow climate | `NaN -> UNASSESSED`, sıfır sessiz ağırlık yeniden dağıtımı | `PASS` |
| Missing required input layer | `ValueError` ile fail-closed red | `PASS` |
| 8-neighbor polygonization & cross-tile flag | Deterministik `candidate_id`, `surface_area > 1.40 * planimetric_area` (`45°`), sınır bayrağı | `PASS` |
| Empirical validation gate | `RELEASE_AREA_EMPIRICAL_VALIDATION_NOT_AVAILABLE`, `roc_auc=None` | `PASS` |
