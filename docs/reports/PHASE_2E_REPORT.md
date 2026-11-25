# Phase 2E tarihsel veri ve kalite kabulü

25 Kasım 2026 · OpenAI Codex · ACCEPTED / CLOSED

| Kapı | Sonuç | Ölçüm |
| --- | --- | --- |
| Tarihsel FIRMS | PASS | NOAA-20 Standard, 22 Haziran 2022, tek HTTP 200, 11.206 bayt, 138 tarihsel termal tespit PostGIS'te. Reddedilen ve mükerrer satır sıfır. |
| Tarihsel Open-Meteo | PASS | 22 Haziran 2025, iki HTTP 200, Historical Forecast 997 bayt ve ERA5 reanaliz 996 bayt. Her birinde 48 saatlik değişken değeri, eksik sıfır. |
| Manifest ve lineage | PASS | Üç immutable manifest, ham ve canonical hash'ler ve manifest kimlikleri yerel ham gövdelerle çevrimdışı doğrulandı. |
| Kalite ve karantina | PASS | Gerçek üç makbuz ACCEPTED, karantina sıfır. Geçersiz gövde, kısmi veri, rol yetkisi ve replay izole fixture ile doğrulandı. |
| Bilimsel zaman | PASS | Ayrı FORECAST ve REANALYSIS kökenleri. FIRMS Standard arşiv akışı canlı tazelikten ayrı. Yayın kanıtı UNKNOWN, tüm örneklerde as-of false. |
| Bütçe ve otomasyon | PASS | Üç küçük API çağrısı, toplam 13.199 bayt. Otomatik toplama kapalı. |
| Pilot geometri hazırlığı | PASS | OSM relation 223136, TR-48, sürüm 78. 0,001 derece sadeleştirilmiş WGS84 polygon geçerli, ODbL 1.0, OpenStreetMap contributors. Referans aday olarak yerelde. Üretim AOI ve sınır kabulü açık. |
| Testler | PASS | 14 hedefli test. `0008_historical_acquisition` eklemeli migration ve sıfır drift. |
| Phase 4 hazırlığı | PASS | Kaynak, hak, zaman, coverage ve split kapıları ayrı matriste. |

Önceki üç canlı FIRMS yanıtı boş kalır. 138 satır tarihsel uydu tespitidir. Gerçek yangın olayı sayısı veya negatif etiket üretilmedi. Meteoroloji canlı kayıtları `3 / 3 / 1314` korundu. [Tarihsel edinim](../HISTORICAL_DATA_ACQUISITION.md) · [Bilimsel matris](../SCIENTIFIC_DATA_READINESS.md) · [OSM kaynak kaydı](https://www.openstreetmap.org/relation/223136)
