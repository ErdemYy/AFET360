# AFET360 — MET-6 Kontrollü Atmosferik Veri Edinimi Raporu

**Tarih:** 2026-12-16 | **Bütçe Kapısı:** 50 MiB MET-6 üst sınırı (MET-3 1,25 GiB bütçesinden tamamen ayrı)

## 1. CDS Tek Eşzamanlılık ve Kaynak Seçimi
- MET-3 Tmin smoke isteği (`5c1d87e1-7f92-4246-9ead-00fc81c45d33`) ECMWF CDS kuyruğunda hâlâ `QUEUED` durumundadır (`1/3` smoke, `0/105` ulusal üretim, MET-3 defteri `75.273.766 B / 1,25 GiB`).
- ECMWF tek-eşzamanlı-istek politikasını ihlal etmemek için MET-6 kapsamında **paralel yeni CDS isteği oluşturulmamıştır (`cds_parallel_request_submitted = false`)**.
- Bunun yerine açık, lisanslı ve TLS doğrulamalı **Open-Meteo Historical Forecast API (CC BY 4.0)** üzerinden 12 basınç seviyesi (`1000, 975, 950, 925, 900, 850, 800, 700, 600, 500, 400, 300 hPa`) + yüzey `CAPE`, `CIN`, `surface_pressure`, `2m T/Td`, `10m rüzgâr` içeren 4 gerçek Türkiye vaka pilotu edinilmiştir.
- Ayrıca **NOAA IGRA v2** açık radiosonde istasyon listesi (`igra2-station-list.txt`) yalnızca HTTP `HEAD` ile doğrulanmıştır (`HTTP 200`, `260.950 B` — gelecekteki yüksek çözünürlüklü sounding eşleştirmesi için açık kamu malı aday).

## 2. Edinilen Gerçek Pilot Varlıkları (Smoke-First)

| Vaka ID | Referans İstasyon | Sınıf | Tarih (UTC) | Saat | Transfer (B) | SHA-256 (İlk 16) | Durum |
|---|---|---|---|---:|---:|---|---|
| `met6_case_01_giresun_20230903` *(Smoke)* | `ghcn:TUM00017034` | `METEOROLOGICAL_EXTREME_CASE` | 2023-09-03 | 24 | 12.714 | `d79751e91af4669c` | `VERIFIED_COMPLETE` |
| `met6_case_02_edirne_20231104` | `isd:17050099999` | `METEOROLOGICAL_EXTREME_CASE` | 2023-11-04..05 | 48 | 21.585 | `a65c9767927199e0` | `VERIFIED_COMPLETE` |
| `met6_case_03_isd17080_gust` | `isd:17080099999` | `METEOROLOGICAL_EXTREME_CASE` | 2023-07-27 | 24 | 12.646 | `3aad20e8f164d7f8` | `VERIFIED_COMPLETE` |
| `met6_case_04_kutahya_rain` | `isd:17155099999` | `METEOROLOGICAL_EXTREME_CASE` | 2024-11-26 | 24 | 12.601 | `965cbb6796fdc3e1` | `VERIFIED_COMPLETE` |
| **Toplam** | **4 Vaka** | — | **120 Saat** | **120** | **59.546 B** | — | **%0,1136 / 50 MiB** |

## 3. Gerçek Kaynak ve Bellek Ölçümleri
- Toplam dış transfer: **59.546 B (~58,1 KiB)** — 50 MiB üst sınırının **%0,1136**'sı.
- Toplam çalışma süresi (ISD referans tarama + 4 vaka indirme + 120 saatlik dikey profil/shear/SRH/donma seviyesi analizi): **103,44 s** (CPU-only).
- Peak izlenen Python belleği (`tracemalloc`): **232,12 MiB** (2 GiB hedefinin çok altında).
- Ham JSON dosyaları yalnızca `.local/research/meteorology/met6/raw/` altında (Git dışı) saklanır.
