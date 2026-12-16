# AFET360 — MET-1 Kontrollü NOAA ISD / Global Hourly Edinim Raporu

**Tarih:** 2026-12-16 · **Ürün:** NOAA NCEI **Global Hourly** (tam ISD CSV — `ISD-Lite` değildir) · **Kaynak:** `https://noaa-global-hourly-pds.s3.amazonaws.com/{YEAR}/{USAF}{WBAN}.csv` (TLS doğrulamalı).  
**Transfer:** **`21.635.671 B` (`20,63 MiB`)** (`<= 45 MiB` alt bütçesi içinde).

## 1. Seçilen 7 Pilot İstasyon × 2 Yıl (`2023–2024` = `14` İstasyon-Yılı)
| İstasyon ID (`USAF+WBAN`) | Ad | İl | Bölge | WMO ID | ICAO | Yükseklik (m) |
| --- | --- | --- | --- | --- | --- | ---: |
| `17155099999` | KUTAHYA | Kütahya | Aegean | 17155 | — | 969,0 |
| `17020099999` | BARTIN | Bartın | Black Sea | 17020 | — | 33,0 |
| `17080099999` | CANKIRI | Çankırı | Central Anatolia | 17080 | — | 751,0 |
| `17046099999` | ARDAHAN | Ardahan | Eastern Anatolia | 17046 | — | 1.829,0 |
| `17050099999` | EDIRNE | Edirne | Marmara | 17050 | — | 51,0 |
| `17238099999` | BURDUR | Burdur | Mediterranean | 17238 | — | 967,0 |
| `17098199999` | SIIRT | Siirt | Southeastern Anatolia | 17098 | `LTCL` | 609,9 |

## 2. Normalizasyon ve Kalite Özeti
- Toplam normalize gözlem: **`344.209`** (`320.594` `VALID`, `239` `SUSPECT`, `0` `REJECTED`, `23.376` `UNASSESSED` [eksik sentinel `+9999`/`99999` ve sakin rüzgârda tanımsız yön `null`], `161` iz yağış `is_trace=true`).
- Zorunlu (`TMP`, `DEW`, `WND`, `SLP`, `VIS`, `REPORT_TYPE`) ve ek (`AA1` açık `interval_hours` ile örtüşen periyot çift-sayım korumalı yağış, `OC1` rüzgâr hamlesi) bölümler ayrı işlenmiştir.
- Düzensiz saatlik gözlemler eksiksiz saatlik grid varsayılmamış, eksik saatler asla `0` ile doldurulmamıştır.
