# AFET360 — MODEL-03D-ACQ-01: GloFAS v5 Veri Kalitesi ve v4 Karşılaştırma Raporu

- **Tarih:** 1 Ocak 2027
- **İncelenen Dosya:** `smoke_2024_07.zip` → `data_version-5.0_consolidated.nc` (`2.122.527 B`)

---

## 1. NetCDF Bilimsel Kalite Kontrolü (`qa_passed = True`)

| Denetim | Beklenen | Gözlemlenen | Sonuç |
| --- | --- | --- | :-: |
| Ürün Sürümü | `version_5_0` (`consolidated`) | `data_version-5.0_consolidated.nc` | **PASS** |
| Değişken & Birim | Akarsu debisi (`m³/s`) | `avg_dis` (`Time-mean discharge from rivers or streams`), `m**3 s**-1` | **PASS** |
| Grid & Çözünürlük | `0,05°`, `[34..44°N, 23..48°E]` | `(31, 200, 500)`, `lat 34,025..43,975`, `lon 23,025..47,975`, `step=0,05°` | **PASS** |
| Zaman Ekseni | `31` gün (`2024-07`) | `31/31` gün (`2024-07-02..2024-08-01`, 24s geri ortalamalı `valid_time`) | **PASS** |
| Negatif / Geçersiz Değer | `0` negatif | `0` negatif; kara geçerlilik oranı `%68,90` (`min=0,0`, `p50=0,0156`, `p95=11,4844`, `max=7.773,2812 m³/s`) | **PASS** |

---

## 2. GloFAS v4 (`Open-Meteo`) vs GloFAS v5 (`EWDS`) Pilot Karşılaştırması (`2024-07`, `31` Gün)

| Pilot Havza | v4 Koordinatı (`0,05°`) | v4 Ortalama (`m³/s`) | v5 Aynı Hücre (`m³/s`) | Fark (`v5 - v4`) | Pearson `r` | Bilimsel Bulgu |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| `pilot-01-western-black-sea` | `41,975, 33,925` | `3,1971` | `0,0181` | `-3,1790` | `0,8773` | **v5 akarsu ağı 1 hücre kaymış** |
| `pilot-02-meric-ergene` | `41,625, 26,525` | `8,7335` | `0,0000` | `-8,7335` | `N/A` | **v5 ana kolu komşu hücrede** |
| `pilot-03-western-mediterranean` | `36,875, 30,875` | `13,7923` | `0,0015` | `-13,7907` | `0,5016` | **v5 drenaj ağı yeniden haritalanmış** |
| `pilot-04-lower-seyhan` | `36,775, 35,125` | `31,8684` | `77,0252` | `+45,1568` | `0,6486` | **v5 farklı akım ölçeği** |

**Kritik Sonuç:** GloFAS `version_5_0` ve `version_4_0` aynı LISFLOOD akarsu ağı hücrelerini paylaşmaz; sürüm ve kaynak farkları kesinlikle ayrı tutulmalı ve v5 çekimi sonrası tüm `239` L6 / `2.416` L8 havza çıkışları v5 drenaj haritası üzerinde yeniden eşlenmelidir. GloFAS reanalizi DSİ AGİ yer ölçümü yerine geçmez.
