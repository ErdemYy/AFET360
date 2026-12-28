# AFET360 — FL-1 Kaynak Kullanımı ve Transfer Bütçesi Raporu (Ölçülen)

**Tarih:** 14 Aralık 2026

| Kaynak Metriği | FL-1 Sert Üst Sınır | Ölçülen Gerçek Değer | Kullanım Oranı | Durum |
| --- | --- | --- | --- | --- |
| **Toplam Ağ Transferi** | `2.147.483.648 B` (`2,00 GiB`) | **`337.809.050 B` (`322,16 MiB`)** | `%15,73` | **PASS** |
| **Kalıcı Bilimsel Disk (`.local/research/flood/fl1/`)** | `2.147.483.648 B` (`2,00 GiB`) | **`356.018.726 B` (`339,53 MiB`)** | `%16,58` | **PASS** |
| **Pik Geçici Disk (`temp/*.part`)** | `2.147.483.648 B` (`2,00 GiB`) | **`67.648.957 B` (`64,52 MiB`)** | `%3,15` | **PASS** |
| **Pik İzlenen RAM (`tracemalloc`)** | `4.294.967.296 B` (`4,00 GiB`) | **`73.737.245 B` (`70,32 MiB`)** | `%1,72` | **PASS** |
| **Kalan Boş Disk (`C:\`)** | `>= 15,00 GiB` | **`~51,9 GiB` boş** | Güvenli | **PASS** |

- Ham dosyalar (`10` varlık): `geoBoundaries-TUR-ADM1.geojson` (`9,67 MiB`), `hybas_eu_lev06_v1c.zip` (`12,74 MiB`), `hybas_eu_lev08_v1c.zip` (`31,89 MiB`), `HydroRIVERS_v10_eu_shp.zip` (`64,52 MiB`), 6 adet Copernicus DEM GLO-30 paftası (`203,35 MiB`).
- Türev dosyalar (`28` GeoTIFF + JSON indeksler/manifestler): `~17,37 MiB`.
- Hiçbir ham arşiv veya türev raster Git'e veya Graphify'a alınmamıştır (`.local/` hariç).
