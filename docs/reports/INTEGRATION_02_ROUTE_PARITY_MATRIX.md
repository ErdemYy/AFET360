# INTEGRATION-02 · Rota matrisi

28 Aralık 2026 · #66 `1f174e4` · Chromium · Tek Next.js ve FastAPI/PostGIS

68 modül ekranı, ana harita, beş harita modu ve sistem sayfası. 75 × 5 = 375 doğrudan açılış. PASS için HTTP 200, boş olmayan içerik, belge genişliğinin ekranı aşmaması ve yakalanmamış sayfa hatası olmaması arandı. 320 ve 768 EN/açık, diğerleri TR/koyu. `/system` bağımsız TR sayfasıdır. Görüntüleme süresinde 143 ayrı yerel API yolunda 1073 yanıt kaydedildi. Tümü 200. Bu sayılar her panelin veri doluluğunu veya harici altlık servisinin erişimini ölçmez.

| Rota | 320 | 390 | 768 | 1024 | 1440 |
|---|---|---|---|---|---|
| `/` | PASS | PASS | PASS | PASS | PASS |
| `/?mode=earthquake` | PASS | PASS | PASS | PASS | PASS |
| `/?mode=quality` | PASS | PASS | PASS | PASS | PASS |
| `/?mode=sources` | PASS | PASS | PASS | PASS | PASS |
| `/?mode=weather` | PASS | PASS | PASS | PASS | PASS |
| `/?mode=wildfire` | PASS | PASS | PASS | PASS | PASS |
| `/avalanche` | PASS | PASS | PASS | PASS | PASS |
| `/avalanche/atlas` | PASS | PASS | PASS | PASS | PASS |
| `/avalanche/exposure` | PASS | PASS | PASS | PASS | PASS |
| `/avalanche/history` | PASS | PASS | PASS | PASS | PASS |
| `/avalanche/readiness` | PASS | PASS | PASS | PASS | PASS |
| `/avalanche/release-areas` | PASS | PASS | PASS | PASS | PASS |
| `/avalanche/runout` | PASS | PASS | PASS | PASS | PASS |
| `/avalanche/snowpack` | PASS | PASS | PASS | PASS | PASS |
| `/avalanche/sources` | PASS | PASS | PASS | PASS | PASS |
| `/avalanche/terrain` | PASS | PASS | PASS | PASS | PASS |
| `/avalanche/triggers` | PASS | PASS | PASS | PASS | PASS |
| `/avalanche/verification` | PASS | PASS | PASS | PASS | PASS |
| `/drought` | PASS | PASS | PASS | PASS | PASS |
| `/drought/atlas` | PASS | PASS | PASS | PASS | PASS |
| `/drought/compound` | PASS | PASS | PASS | PASS | PASS |
| `/drought/evapotranspiration` | PASS | PASS | PASS | PASS | PASS |
| `/drought/flash-drought` | PASS | PASS | PASS | PASS | PASS |
| `/drought/forecasts` | PASS | PASS | PASS | PASS | PASS |
| `/drought/hydrological` | PASS | PASS | PASS | PASS | PASS |
| `/drought/impacts` | PASS | PASS | PASS | PASS | PASS |
| `/drought/meteorological` | PASS | PASS | PASS | PASS | PASS |
| `/drought/readiness` | PASS | PASS | PASS | PASS | PASS |
| `/drought/soil-moisture` | PASS | PASS | PASS | PASS | PASS |
| `/drought/vegetation` | PASS | PASS | PASS | PASS | PASS |
| `/earthquake` | PASS | PASS | PASS | PASS | PASS |
| `/earthquake/aftershocks` | PASS | PASS | PASS | PASS | PASS |
| `/earthquake/atlas` | PASS | PASS | PASS | PASS | PASS |
| `/earthquake/clustering` | PASS | PASS | PASS | PASS | PASS |
| `/earthquake/ground-motion` | PASS | PASS | PASS | PASS | PASS |
| `/earthquake/seismicity` | PASS | PASS | PASS | PASS | PASS |
| `/earthquake/sources` | PASS | PASS | PASS | PASS | PASS |
| `/flood` | PASS | PASS | PASS | PASS | PASS |
| `/flood/analysis` | PASS | PASS | PASS | PASS | PASS |
| `/flood/atlas` | PASS | PASS | PASS | PASS | PASS |
| `/flood/history` | PASS | PASS | PASS | PASS | PASS |
| `/flood/hydrology` | PASS | PASS | PASS | PASS | PASS |
| `/flood/sources` | PASS | PASS | PASS | PASS | PASS |
| `/landslide` | PASS | PASS | PASS | PASS | PASS |
| `/landslide/analysis` | PASS | PASS | PASS | PASS | PASS |
| `/landslide/atlas` | PASS | PASS | PASS | PASS | PASS |
| `/landslide/history` | PASS | PASS | PASS | PASS | PASS |
| `/landslide/sources` | PASS | PASS | PASS | PASS | PASS |
| `/landslide/terrain` | PASS | PASS | PASS | PASS | PASS |
| `/landslide/triggers` | PASS | PASS | PASS | PASS | PASS |
| `/meteorology` | PASS | PASS | PASS | PASS | PASS |
| `/meteorology/climatology` | PASS | PASS | PASS | PASS | PASS |
| `/meteorology/convective` | PASS | PASS | PASS | PASS | PASS |
| `/meteorology/dust` | PASS | PASS | PASS | PASS | PASS |
| `/meteorology/ensemble-skill` | PASS | PASS | PASS | PASS | PASS |
| `/meteorology/forecasts` | PASS | PASS | PASS | PASS | PASS |
| `/meteorology/precipitation-wind` | PASS | PASS | PASS | PASS | PASS |
| `/meteorology/readiness` | PASS | PASS | PASS | PASS | PASS |
| `/meteorology/stations` | PASS | PASS | PASS | PASS | PASS |
| `/meteorology/temperature` | PASS | PASS | PASS | PASS | PASS |
| `/meteorology/verification` | PASS | PASS | PASS | PASS | PASS |
| `/meteorology/winter-hazards` | PASS | PASS | PASS | PASS | PASS |
| `/system` | PASS | PASS | PASS | PASS | PASS |
| `/tsunami` | PASS | PASS | PASS | PASS | PASS |
| `/tsunami/atlas` | PASS | PASS | PASS | PASS | PASS |
| `/tsunami/bathymetry` | PASS | PASS | PASS | PASS | PASS |
| `/tsunami/exposure` | PASS | PASS | PASS | PASS | PASS |
| `/tsunami/history` | PASS | PASS | PASS | PASS | PASS |
| `/tsunami/inundation` | PASS | PASS | PASS | PASS | PASS |
| `/tsunami/propagation` | PASS | PASS | PASS | PASS | PASS |
| `/tsunami/readiness` | PASS | PASS | PASS | PASS | PASS |
| `/tsunami/sea-level` | PASS | PASS | PASS | PASS | PASS |
| `/tsunami/source-mechanisms` | PASS | PASS | PASS | PASS | PASS |
| `/tsunami/sources` | PASS | PASS | PASS | PASS | PASS |
| `/tsunami/verification` | PASS | PASS | PASS | PASS | PASS |

## Kabul kapsamı

28 Aralık 2026 · USER_VISUAL_ACCEPTED · [PR #67 görsel sürümü](https://github.com/ErdemYy/AFET360/commit/468746b89e12e06c48a39b3094c77d0cf441e18a). Bu ölçümler ilk backend tabanına aittir. Bilimsel ve teknik durum REVIEW_REQUIRED_WITH_LIMITATIONS. [Ayrı doğrulama kayıtları](INTEGRATION_02_ACCEPTANCE_MATRIX.md)

## INTEGRATION-01R · Ayrı teknik kontrol

`4a95769` ile değişen backend tabanı rota eklemedi. Görsel HEAD ile `apps/web` Git ağacı eşit. Önceki 375 ölçümün kapsamı değiştirilmedi. Dolu izole veritabanıyla yeni taramanın sonuçları [PR #67 teknik kaydında](https://github.com/ErdemYy/AFET360/pull/67) ayrıca izlenir.

Birleşik regresyon `4a95769` ve izole 01R verisiyle 75 rotanın beş genişlikte 375/375 açılışı HTTP 200 döndü. Boş sayfa, belge taşması ve yakalanmamış sayfa hatası gözlenmedi. 176 ayrı yerel API yolundan kaydedilen 1.288 yanıtın 1.273'ü HTTP 200, 15'i HTTP 404 oldu. 404 yanıtları artçı ekranında seçilen dizinin üç ayrıntı isteğinin beş genişlikte tekrarıdır. [Ek deprem testlerindeki üç başarısızlık](INTEGRATION_02_API_PARITY_REPORT.md) nedeniyle rota erişimi veri paritesi olarak yorumlanamaz.
