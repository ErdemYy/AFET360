# AFET360 — DROUGHT-6R Before / After Karşılaştırma Raporu

- **Ulusal Referans Akış Hacmi:** V1 `143,786.17 milyon m³/yıl` (tam hücre `cos(lat)`) -> V2 **`138,880.43 milyon m³/yıl`** (konservatif Türkiye poligon kesişimi).
- **2025 Akış Hacmi:** V1 `86,555.52 milyon m³` -> V2 **`83,549.38 milyon m³`**.
- **Gamma-Zero SRI:** V1'de yalnız Aralık 2025 örneği vardı -> V2'de tüm 444 ay × 5 pencere + persisted-parameter round-trip `PASS` (`0.0` fark).
- **Epizot Kurtarma Koruması:** V1'de eksik adım kurtarma üretebiliyordu -> V2 `detect_sri_episodes_v2()` ile `INTERRUPTED_BY_MISSING_DATA` / `RECOVERY_UNCONFIRMED` kesin ayrıldı.
- **Kar Kuraklığı:** V1'de yalnız snowfall kullanılıyordu -> V2'de SWE-tanımlı bölge + `tp` + `t2m` ile Warm/Dry/Compound ayrımı tamamlandı.
- **JRC GSW:** V1'de occurrence kalıcı/mevsimsel diye adlandırılmıştı -> V2'de geodezik eşit-alan + `historical_detected_water_footprint_area` / `high_occurrence` / `seasonality_month_count` ayrıldı.
