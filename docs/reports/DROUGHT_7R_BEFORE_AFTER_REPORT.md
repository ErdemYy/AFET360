# AFET360 — DROUGHT-7R Önce / Sonra (Before / After) Karşılaştırma Raporu

| Alan | DROUGHT-7 (Önce) | DROUGHT-7R (Sonra) |
|---|---|---|
| Hücre-Düzeyi SRI Kapsamı | Yalnız Aralık 2025 SRI-12 snapshot | Tam `8.258` hücre × `444` ay × `5` pencere × Empirical + Gamma (`V3`) |
| Mekânsal Bileşik Seri | Yalnız Aralık 2025 snapshot | Tam `420` ay (`1991–2025`) × `W1/W3/W6/W12` + 81 il + 115 havza |
| Ulusal Ortak Destek | Hücre ort. SPI/SPEI/SSMI + Agg-Runoff SRI karışık | Yöntem 1 (Ortak Hücre) vs Yöntem 2 (Agg-Runoff) açıkça ayrıldı |
| Sıcaklık Eksik Veri | `nansum` eksik hücreyi 0 gibi toplayabiliyordu | Geçerli hücre ortalaması; tümü NaN -> `hot_stress_status=UNKNOWN` |
| Flash Drought QA | Temel pentad agregasyon | Mükerrer/sırasız tarih, sabit seri, ardışık pentad, `region_id`, round-trip `0.0` |
| CDS Kilit Güvenliği | Kilit koşulsuz siliniyordu | Atomik `O_CREAT | O_EXCL`, disk ön kontrolü, fail-closed |
