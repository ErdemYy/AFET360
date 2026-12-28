# AFET360 — ESHM20 `SA[1.00s]` Izgara Harita Kurtarma Denetimi (EQ-BE4)

- **Tarih:** 4 Aralık 2026 · **Faz:** EQ-BE4
- **Nihai Durum:** **`BLOCKED_UPSTREAM`** (`SA[1.00s]` ızgara haritaları için; `SA[1.00s]` sayısal tehlike eğrileri ise **`84` eğri / `12` konum / `14` yerli düğüm** olarak **`VERIFIED_AVAILABLE`** ve kalıcı DB'dedir).

## 1. Gerçek Kontrollü Erişim Kanıtları (Strict TLS — `verify=False` Yok)

| Deneme / Kaynak | Kapsam | Sonuç | Süre | Aktarılan Bayt |
| --- | --- | --- | ---: | ---: |
| `efehr-services.ethz.ch/hazard/api/v1/maps/area` (EQ-BE3) | Tam Ege (`6.5°×5.5°`) ve 2×2 alt-karo (`3.25°×2.75°`), `SA[1.00s]` `475`/`2475` yıl | Timeout / `HTTP 500` | `>60 s` | `0` geçerli harita |
| `efehr-services.ethz.ch/hazard/api/v1/maps/area` (EQ-BE4 küçük pencere) | `1°×1°` (`28..29, 37..38`) ve `0.5°×0.5°` (`28.0..28.5, 37.0..37.5`), `SA[1.00s]`, `poe=0.002103`, `timespan=1` | **`HTTP 500 Internal Server Error`** | **`60.8 s`** | `21` bayt (`Internal Server Error`) |
| `gitlab.seismo.ethz.ch/api/v4/projects/efehr%2Feshm20/repository/tree?path=additional_materials` | Resmî EFEHR GitLab deposu | `HTTP 200` — yalnızca `comparison_plots`, `source_model_plots`, `README.md` | `<1 s` | Toplu sayısal `SA[1.00s]` grid dosyası yok |
| `hazard.efehr.org` (legacy web portal) | Python OpenSSL/`certifi` strict TLS | `BLOCKED_TLS_CHAIN` (eksik `CN=YE2` ara sertifikası) | — | — |

## 2. Bilimsel Karar ve Gelecek Kurtarma Planı

- **Sahte Raster Üretilmez:** Mevcut `84` `SA[1.00s]` tehlike eğrisinden interpolasyonla sahte `SA[1.00s]` harita yüzeyi üretilmemiştir; toplam doğrulanmış gerçek COG sayısı **`8`** (`PGA` ve `SA[0.20s]` × `475`/`2475` yıl × Ege & Muğla Offshore) olarak korunur.
- **Gelecek Kurtarma Planı:** ETH Zürich `/v1/maps/area` üzerinde `SA[1.00s]` sunucu sorgu indeksi düzeltildiğinde veya resmî EFEHR OpenQuake/GeoTIFF toplu çıktı paketi CC-BY-4.0 ile yayımlandığında mevcut `scripts/acquire_eshm20_hazard.py` + `persist_eshm20_hazard.py` boru hattı ek kod değişikliği olmadan 4 yeni `SA[1.00s]` COG'unu (toplam `12`) ekleyebilecektir.
