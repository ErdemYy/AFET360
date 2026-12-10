# AFET360 — NASA AppEEARS `VNP13A1.002` Bilimsel Eşdeğerlik ve Tamamlama Raporu (`pkg-03`)

**Tarih:** 9 Aralık 2026  
**Durum:** **`COMPLETED` (`232 / 232` 2021–2025 tam kompozit kapsamı, `0,0` NDVI/EVI parity farkı, `%99,2` transfer tasarrufu)**

---

## 1. Etkileşimli Kimlik Doğrulama ve Canlı Pilot Sonucu
- Kullanıcı kendi Earthdata hesabıyla `scripts/wildfire_appeears.py login` üzerinden parolasız-ekran güvenli giriş yaptı; oturum token'ı Git ve Graphify dışında kalan `.local/secrets/appeears_token.json` dosyasına kaydedildi (`EARTHDATA_TOKEN` değiştirilmedi).
- Pilot görevi (`task_id: 39da56b4-ef4f-4068-a876-36eea53cc2d0`, `05-01-2021 .. 06-25-2021`, `projection: native`, `resampling: none`, 4 katman) **`3,533 MiB`** transferle tamamlandı.

## 2. Mevcut Tam-Granül HDF5 ile Birebir Bilimsel Eşdeğerlik (`pilot_parity_report.json`)

| Kompozit (DOY) | `projection == native` | `resampling == none` | `ndvi_mean_delta` | `evi_mean_delta` | `hq_pixel_count_delta` | Sonuç |
| --- | :---: | :---: | ---: | ---: | ---: | :---: |
| `2021113` | `true` | `true` | **`0.0`** | **`0.0`** | **`0`** | **PASS** |
| `2021121` | `true` | `true` | **`0.0`** | **`0.0`** | **`0`** | **PASS** |
| `2021129` | `true` | `true` | **`0.0`** | **`0.0`** | **`0`** | **PASS** |
| `2021137` | `true` | `true` | **`0.0`** | **`0.0`** | **`0`** | **PASS** |

## 3. Üretim Tamamlama Özeti
- Yıllık görevler (`prod_2021_rem`, `prod_2022`, `prod_2023`, `prod_2024`, `prod_2025`) tamamlandı: **`+212` yeni kompozit** eklendi → toplam **`232` benzersiz 8-günlük kompozit** (`2020-12-18 .. 2025-12-31`, 2021–2025 tam kapsam).
- **Transfer:** Tahmini `~12,56 GiB` yerine yalnızca **`99,502 MiB` (`0,097 GiB`)** (**`%99,2` tasarruf**); tüm `232/232` özet dosyasının SHA-256 doğrulaması geçti (`sha_bad = 0`, toplam kalıcı disk **`1,035 MiB`**).
