# AFET360 — AVALANCHE-5 Hedefli Saatlik ERA5-Land ve MET-7 Veri Edinimi Raporu

**Tarih:** 27 Aralık 2026 · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. Bütçe ve CDS Güvenlik Uyumluluğu

- **Tek aktif CDS isteği politikası:** Tüm CDS istekleri ardışık (`sequential`) yürütüldü; MET-3 ve DROUGHT-7 kuyruklarına müdahale edilmedi.
- **TLS doğrulaması:** `verify=True` aktif; kimlik bilgileri görüntülenmedi ve Git'e alınmadı; arka plan downloader başlatılmadı (`background_downloader_active = false`).
- **İlk smoke kapısı:** `233.584 B` (`0,223 MiB <= 20 MiB`).
- **Toplam yeni dış transfer:** **`50.605.852 B` (`48,2615 MiB <= 250 MiB` — bütçenin `%19,3`'ü)**; **Retry/failed bayt:** **`0 B`**.
- **Yerel disk kullanımı:** **`48,27 MiB <= 2 GiB`** · **Peak OS RSS:** **`168,32 MiB <= 2 GiB`** · **CPU:** `<= 2` thread, **`12,41 s`** boru hattı süresi.
- **MET-7 arşiv yeniden kullanımı:** `0 B` ek transfer (`59` GHCN-Daily + `14` ISD Global Hourly arşivi).

## 2. Gerçek CDS İstek Defteri (`av5_cds_acquisition_ledger.json`)

| İstek Anahtarı | Gerçek `provider_request_id` | Durum | İndirilen (B) | Değişken / Adım | SHA-256 |
| --- | --- | --- | ---: | --- | --- |
| `era5l_hourly_van_bahcesaray_ep_2020_02_winter_storm` (Smoke) | `6ad79adb-dc36-480e-bf2d-948a751152c0` | `VERIFIED_COMPLETE` | 233.584 | `12/12` · `240 h` | `79aa2b37d22e6700bc1016bedb55b6820673c6899957c94053d39a470acad739` |
| `era5l_hourly_six_pilot_corridor_ep_2020_02_winter_storm` | `e669e5b7-9acc-4624-b37e-b048d649c307` | `VERIFIED_COMPLETE` | 17.134.272 | `12/12` · `240 h` | `0fd1ea0fb6cf1bc1528f03105c8fcc7bf6118e650c19559c03d946f708bc9c96` |
| `era5l_hourly_six_pilot_corridor_ep_2022_03_peak_snow_warming` | `c71a6cee-50e2-4b8b-a7a0-7d36b21ae0fd` | `VERIFIED_COMPLETE` | 17.041.839 | `12/12` · `240 h` | `2ee475d638c47198d4059368e2b23560094f6ae07554ef1458b5d111ca11023b` |
| `era5l_hourly_six_pilot_corridor_ep_2024_02_winter_control` | `5b78b79f-3d98-43ad-8035-0c5197104d5e` | `VERIFIED_COMPLETE` | 16.196.157 | `12/12` · `240 h` | `463c42bad6023400b4ed6a8d9be1a49121ffd55f09e5a9c9c07e790fa38dcbc2` |

Edinilen `12 / 12` doğrulanmış ERA5-Land saatlik değişkeni: `t2m`, `d2m`, `u10`, `v10`, `tp`, `sf`, `sd`, `sde`, `rsn`, `smlt`, `snowc`, `sp`.
