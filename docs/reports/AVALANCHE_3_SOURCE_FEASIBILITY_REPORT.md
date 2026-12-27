# AFET360 — AVALANCHE-3 Veri Kaynağı Fizibilite ve Lisans Raporu

**Tarih:** 27 Aralık 2026 · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

---

| Kaynak / Ürün | Sağlayıcı / Koleksiyon | Sürüm | Kimlik Doğrulama | Lisans | AV-3 Statüsü |
| --- | --- | --- | --- | --- | --- |
| **ERA5-Land Aylık (`sd, sde, rsn, sf, smlt`)** | ECMWF C3S (DROUGHT-6R yerel arşiv) | `00:00 UTC` onarımlı | Yeniden kullanım (`0 B`) | Copernicus C3S | **REUSED_VERIFIED (444 ay)** |
| **MODIS Terra (`MOD10A1.061`)** | NASA NSIDC → Microsoft Planetary Computer (`modis-10A1-061`) | `v061` | Açık anonim SAS (`/api/sas/v1/sign`) | NASA Open Data / MPC | **PILOT_ACQUIRED (12 sahne)** |
| **MODIS Aqua (`MYD10A1.061`)** | NASA NSIDC → Microsoft Planetary Computer (`modis-10A1-061`) | `v061` | Açık anonim SAS (`/api/sas/v1/sign`) | NASA Open Data / MPC | **PILOT_ACQUIRED (12 sahne)** |
| **Sentinel-2 L2A (`B03, B11, SCL`)** | ESA Copernicus → Microsoft Planetary Computer (`sentinel-2-l2a`) | `PB 05.10` | Açık anonim SAS | Copernicus Open Data | **PILOT_ACQUIRED (12 sahne)** |
| **Sentinel-1 IW GRD** | ESA Copernicus → Microsoft Planetary Computer (`sentinel-1-grd`) | `L1 GRD` | Açık STAC metadata | Copernicus Open Data | **METADATA_VERIFIED / `WET_SNOW_PROCESSING_NOT_READY`** |
| **NASA Earthdata Doğrudan** | NASA LP DAAC / NSIDC | `v061` | `AUTH_REQUIRED` (yerel kimlik yok) | NASA Open Data | **NOT_USED (`AUTH_REQUIRED`)** |
| **Copernicus CDSE Doğrudan** | ESA CDSE | L2A / GRD | `AUTH_REQUIRED` (yerel kimlik yok) | Copernicus Open Data | **NOT_USED (`AUTH_REQUIRED`)** |
| **MGM Yüksek İrtifa Kar İstasyonları** | MGM | — | `BLOCKED_PERMISSION_REQUIRED` | Kurumsal kısıtlı | **BLOCKED (`0 B`)** |

- TLS doğrulaması tüm isteklerde açıktır (`GDAL_HTTP_UNSAFESSL=NO`).
- Geçici SAS belirteçleri yalnızca bellekte kullanılmış, depo, JSON, rapor veya loglara **asla kaydedilmemiştir** (`sas_tokens_persisted=false`).
