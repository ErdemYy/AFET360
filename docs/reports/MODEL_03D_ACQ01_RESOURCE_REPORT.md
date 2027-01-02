# AFET360 — MODEL-03D-ACQ-01: Transfer ve Kaynak Kullanım Raporu

- **Tarih:** 1 Ocak 2027

---

## 1. Transfer Bütçesi Muhasebesi

| Kalem | Onaylı Limit | Gerçekleşen | Durum |
| --- | ---: | ---: | :-: |
| Pilot smoke (`smoke_2024_07`) | `<= 10,0000 MiB` (`10.485.760 B`) | **`2,0247 MiB`** (`2.123.014 B`) | **PASS** |
| Toplam EWDS transferi | `<= 300,0000 MiB` (`314.572.800 B`) | **`2,0247 MiB`** (`2.123.014 B`) | **PASS (Bütçe Kapısında Durduruldu)** |
| Kalan onaylı bütçe | — | `297,9753 MiB` (`312.449.786 B`) | — |
| 46 yıllık (`1980–2025`) gerçek hacim projeksiyonu | `300,00 MiB` *(mevcut)* | **`~1.097,37 MiB` (`~1,07 GiB`)** | **Yeni Bütçe Onayı Gerekli** |
| Yeni VIIRS / DEM / GFS indirmesi | `0 B` | **`0 B`** | **PASS** |

---

## 2. Doğrulanmış Yerel Dosyalar (`.local/research/flood/glofas_v5/` — Git & Graphify Dışı)

- `downloads/smoke_2024_07.zip` (`2.123.014 B`): SHA-256 `69e1d4d0af571d45d96c825ec8041886d8a6e754cdbf2756b0d09f74e52470f3`
- `downloads/smoke_2024_07_extracted/data_version-5.0_consolidated.nc` (`2.122.527 B`): SHA-256 `fc17af2f6983f78b0a3f61f16ed88b3188a9e8c96de97af5fe2dcd28c60d1b87`
- `ewds_checkpoint.json`: `1/1` smoke `VERIFIED_COMPLETE`, `46/46` yıllık paket (`1980–2025`) `NOT_SUBMITTED`, `0` aktif EWDS işi.
