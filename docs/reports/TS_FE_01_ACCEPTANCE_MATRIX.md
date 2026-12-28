# TS-FE-01 · Kabul matrisi

28 Aralık 2026 · Görsel kabul `USER_VISUAL_ACCEPTED`. Bilimsel ve teknik durum `REVIEW_REQUIRED_WITH_LIMITATIONS`.

Proje sahibi PR #64 tabanındaki [PR #65](https://github.com/ErdemYy/AFET360/pull/65) için 12 ekranın tamamını görsel olarak onayladı. Kabul edilen sürüm `67b4189d2370b94f895cd1f82040973b8478316b`, [Full CI 52303405743](https://github.com/ErdemYy/AFET360/actions/runs/52303405743) 19/19 PASS.

| Rota | Gerçek önizlemede kontrol | İncelenen konu | Görsel kabul |
|---|---|---|---|
| /tsunami | PASS · 4 görünüm | Kıyı kapsamı ve model hazırlığı ayrımı | USER_VISUAL_ACCEPTED |
| /tsunami/atlas | PASS · 6 görünüm | Kesikli geçici zarflar, il sınıfları ve mobil katmanlar | USER_VISUAL_ACCEPTED |
| /tsunami/history | PASS · 6 görünüm | BCE/CE, sınıflar ve boş olay listesi | USER_VISUAL_ACCEPTED |
| /tsunami/bathymetry | PASS · 8 görünüm | Dönüştürülmemiş datumlar, karşılaştırma ve boş profiller | USER_VISUAL_ACCEPTED |
| /tsunami/source-mechanisms | PASS · 6 görünüm | Hiposantr, centroid ve alternatif NP1/NP2 | USER_VISUAL_ACCEPTED |
| /tsunami/propagation | PASS · 6 görünüm | Pilot seçimi, CFL ve sanal ölçüm özetleri | USER_VISUAL_ACCEPTED |
| /tsunami/inundation | PASS · 4 görünüm | Dört girdi engeli ve DSM taraması | USER_VISUAL_ACCEPTED |
| /tsunami/exposure | PASS · 4 görünüm | Senaryosuz tampon envanteri, WorldPop 2020 | USER_VISUAL_ACCEPTED |
| /tsunami/sea-level | PASS · 3 görünüm | İstasyon çözünürlüğü ve boş ölçüm serisi | USER_VISUAL_ACCEPTED |
| /tsunami/verification | PASS · 5 görünüm | Dokuz doğrulama sınıfı, küçük örneklem ve NULL | USER_VISUAL_ACCEPTED |
| /tsunami/sources | PASS · 3 görünüm | Lisans, erişim ve edinim ayrımı | USER_VISUAL_ACCEPTED |
| /tsunami/readiness | PASS · 5 görünüm | Pasif sözleşme ile kurum bülteni ayrımı | USER_VISUAL_ACCEPTED |

Kabul yalnızca ekranların görsel sunumunu kapsar. Yeni faz, canlı veri bağlantısı veya yayın onayı verilmedi.