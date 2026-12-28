# AFET360 — LS-4 Kontrollü Meteorolojik Veri Edinim Raporu

**Tarih:** 2026-12-16  
**Aşama:** LS-4 — Meteorological Acquisition (5 Doğrulanmış Epizot)  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

---

## 1. Kaynak Seçimi, Semantik ve Ampirik Keşif

- **Kullanılan açık kaynak:** Open-Meteo Historical Weather API (`https://archive-api.open-meteo.com/v1/archive`), açık model seçimi **`models=era5`** (`ECMWF ERA5` `0.25°` ≈ `27,8 km`, saatlik, `CC BY 4.0`, UTC).
- **Önemli ampirik keşif (`era5_land` probu):** İlk kontrollü `models=era5_land` (`0.1°`) probunda (`258.737 B`) toprak nemi (`864/864`) dolu gelmesine karşın `precipitation` serisinin `0/864` (`null`) döndüğü tespit edilmiştir. Sıfır-doldurma yasağı sayesinde bu eksiklik anında yakalanmış ve saatlik yağışta `%100` tamlık sağlayan açık **`models=era5`** serisine geçilmiştir. İki ECMWF tabanlı reanalysis ürünü asla bağımsız doğrulama kaynakları sayılmaz.
- **Bilimsel sınırlamalar:**
  - Open-Meteo ERA5 verisi **doğrudan MGM yağış istasyonu gözlemi DEĞİLDİR** (`is_station_observation = false`).
  - Retrospektif reanalysis ürünüdür (`as_of_eligible = false`); olay anında operasyonel olarak mevcut olduğu varsayılmaz.
  - MGM istasyon verileri `PURCHASE_REQUIRED` olarak korunmuştur (bypass edilmedi).
  - Muğla Wildfire ERA5 verileri Doğu Karadeniz için kullanılmamıştır.

---

## 2. Gerçek Transfer ve Artefakt Muhasebesi (Bütçe: `<= 100 MiB`)

| Edinim Kalemi | Dosya / Pafta | Gerçek Transfer (B) | Durum |
|---|---|---:|---|
| LS-3R Resmî GLO-30 WBM Su Maskesi | `2` GeoTIFF (`N40_E040`, `N41_E040`) | `112.609 B` (`0,11 MiB`) | 2/2 ETag/MD5 + SHA-256 PASS |
| Open-Meteo `era5_land` ilk prob (null yağış tespiti) | `5` JSON | `258.737 B` (`0,25 MiB`) | Kayıtlı (yağış `0/864` nedeniyle reddedildi) |
| **Open-Meteo `era5` birincil seri (5 epizot)** | **`5` JSON** | **`258.741 B` (`0,25 MiB`)** | **5/5 `%100` saatlik tamlık, SHA-256 kayıtlı** |
| **LS-3R + LS-4 Toplam Yeni Dış Transfer** | — | **`630.087 B` (`0,60 MiB`)** | **`<= 100 MiB` bütçesinin `%0,6`'sı** |

### 5 Doğrulanmış Epizot SHA-256 Manifesti (`ls4_meteorological_manifest.json`)
- `hopa_2015`: `49.837 B`, SHA-256 `3f0c2661c759d526...`, ERA5 hücresi `(41.5, 41.5)`
- `persembe_2016`: `51.203 B`, SHA-256 `5e31967fbbcd75b8...`, ERA5 hücresi `(41.0, 37.75)`
- `besikduzu_2016`: `49.835 B`, SHA-256 `032fe6a9087aa610...`, ERA5 hücresi `(41.0, 39.25)`
- `kaptanpasa_2017`: `58.030 B`, SHA-256 `1b1465f04e6186f6...`, ERA5 hücresi `(41.0, 40.75)`
- `dogankent_2020`: `49.836 B`, SHA-256 `bb91292fad119d5b...`, ERA5 hücresi `(40.75, 38.75)`
- Engellenen 3 `YEAR` epizodu (`hopa_2012`, `kaptanpasa_2015`, `of_2020`): `0 B` transfer, `BLOCKED_YEAR_PRECISION_ONLY`.
