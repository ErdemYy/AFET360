# AFET360 — MET-6 Yıldırım, Radar ve Meteoroloji Uydusu Kaynak Raporu

**Tarih:** 2026-12-16 | **Yıldırım Gözlem Durumu:** `METADATA_ONLY_BLOCKED` (`observed_flash_count = NULL`, `observed_flash_density_km2_yr = NULL`)

| Kaynak | Modalite | Türkiye Kapsamı | Zaman Kapsamı | Erişim & Lisans Durumu | Bilimsel Kısıt |
|---|---|---|---|---|---|
| **EUMETSAT MTG Lightning Imager (LI)** | Optik toplam yıldırım (IC+CG) | `FULL_TURKIYE` (0° GEO) | 2024 sonu – güncel | `AUTH_OR_REGISTRATION_REQUIRED` | Operasyonel arşiv henüz çok yıllı klimatoloji için kısadır. |
| **NASA ISS-LIS** | Optik yıldırım | `DISCONTINUOUS_LEO_ORBIT` (51,6° eğim) | 2017-03 – 2023-11 | `AUTH_OR_REGISTRATION_REQUIRED` | Alçak yörünge (~90 s geçiş); kesintisiz vaka doğrulaması sağlayamaz. |
| **NASA TRMM-LIS** | Optik yıldırım | `PARTIAL_SOUTHERN_TURKIYE_ONLY` (≤~38°K) | 1998-01 – 2015-04 | `AUTH_OR_REGISTRATION_REQUIRED` | Yalnız Güney Türkiye; Karadeniz, Marmara ve İç/Doğu Anadolu'nun çoğu kapsam dışıdır. |
| **NOAA GOES GLM** | Optik yıldırım | `OUT_OF_COVERAGE_AMERICAS` | 2017 – güncel | `NOT_APPLICABLE_OUT_OF_COVERAGE` | Amerika yarımküresi; Türkiye kapsamı sıfırdır. |
| **MGM Ulusal Radar & Yıldırım Ağı** | Radar & yer CG yıldırım | `FULL_TURKIYE` | Operasyonel | `BLOCKED_ACCESS_LICENSE` | Açık toplu API/yeniden dağıtım lisansı yok; erişim kısıtı korunur. |
| **EUMETSAT MSG/MTG IR (SEVIRI/FCI)** | Uydu IR bulut tepesi | `FULL_TURKIYE` | 2004+ / 2024+ | `OPEN_METADATA_ONLY_UNACQUIRED` | IR parlaklık sıcaklığı radar yansıtırlığı değildir; 50 MiB pilot bütçesi nedeniyle ham raster indirilmedi. |

**Kesin Kural:** Gerçek yıldırım tespiti olmadan `flash_count` ve `flash_density` `NULL` kalır; yüksek CAPE'den sahte yıldırım gözlemi asla üretilmez.
