# AFET360 — AVALANCHE-3 ERA5-Land Kar Arşivleri Yeniden Kullanım Raporu

**Tarih:** 27 Aralık 2026 · **Yeni Dış Transfer:** **`0 B`** · **Kapsam:** `444` ay (`1989-01` .. `2025-12`)

---

## 1. Kaynak Metadata Üzerinden Doğrulanmış Gerçek Değişkenler

`DROUGHT-6R` (`era5_land_group_d`), `DROUGHT-4` (`raw_group_c`) ve `DROUGHT-1` (`raw/era5_land`) yerel NetCDF arşivleri salt okunur `h5py` ile doğrulandı:

| Provider Short Name | NetCDF `long_name` | Gerçek Birim (`units`) | Fiziksel Anlam | Değişken Sınıfı |
| --- | --- | --- | --- | --- |
| `sd` | Snow depth | **`m of water equivalent`** | **Kar Su Eşdeğeri (SWE)** (`1 m w.e. = 1000 mm`) | Durum (Aylık ortalama) |
| `sde` | Snow depth | **`m`** | **Fiziksel Kar Kalınlığı** | Durum (Aylık ortalama) |
| `rsn` | Snow density | **`kg m**-3`** | **Yığın Kar Yoğunluğu** | Durum (Aylık ortalama) |
| `sf` | Snowfall | **`m of water equivalent`** | **Kar Yağışı** (`2022-09..2024-02` `00:00` UTC onarımlı) | Birikimli akı |
| `smlt` | Snowmelt | **`m of water equivalent`** | **Kar Erimesi** (`2022-09..2024-02` `00:00` UTC onarımlı) | Birikimli akı |
| `snowc` | Snow cover | `%` | Kar örtüsü oranı (DR-4 arşiv doğrulandı) | Durum |
| `t2m` / `tp` | 2m Temp / Total Precip | `K` / `m` | Sıcaklık ve toplam yağış bağlamı (DR-1/DR-2R doğrulandı) | Durum / Birikimli |

- `sd` ve `sde` ayrımı varsayımla değil doğrudan NetCDF `units` özniteliği üzerinden doğrulanmıştır.
- `2022-09`..`2024-02` ECMWF bilinen birikimli değişken hatası için `era5l_group_d_accum_2022_09_12_00utc.nc`, `2023_01_12_00utc.nc` ve `2024_01_02_00utc.nc` dosyalarının SHA-256 bütünlüğü doğrulanarak yeniden kullanılmıştır.
- Mevcut arşivler tekrar indirilmemiştir (`0 B`).
