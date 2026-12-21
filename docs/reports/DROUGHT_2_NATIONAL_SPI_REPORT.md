# DROUGHT-2 — Ulusal SPI-1/3/6/9/12/24 Üretim Raporu

- **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`
- **Baseline:** `ERA5_LAND_MONTHLY_PRCP_1991_2020_V1` (`parameter_artifact_sha256`: `64cb25d7f421ecc3981a1277a85bb8fc4e01e2bfcd48064d2a181b43c618eb0f`)
- **Çıktı Arşivi (Git Dışı):** `.local/research/drought/dr2/era5_land_turkiye_spi_1_3_6_9_12_24_1989_2025.npz` (`76.622.763 B`, SHA-256: `7c07c9a5b13d695eb50994536c1bd445e7553d605da398a29fbdb3d6f38bae84`)

## 1. 7 İklim Bölgesi Ön Pilot Sonuçları (2021–2025 `OUT_OF_REFERENCE_APPLICATION`, SPI-3)

| Bölge / Örnek Nokta | Hücre Kimliği | Enlem / Boylam | SPI-3 Min (2021–2025) | SPI-3 Maks (2021–2025) | Kırpılan Ay |
| --- | --- | --- | ---: | ---: | ---: |
| Karadeniz (Rize) | `era5l_r015_c150` | `41.0, 40.5` | `-4.7534` (sınır) | `1.3070` | 2 |
| Marmara (Bursa) | `era5l_r023_c036` | `40.2, 29.1` | `-4.3569` | `1.2762` | 0 |
| Ege (İzmir) | `era5l_r041_c017` | `38.4, 27.2` | `-3.5816` | `1.3654` | 0 |
| Akdeniz (Antalya) | `era5l_r056_c051` | `36.9, 30.6` | `-3.4323` | `0.9371` | 0 |
| İç Anadolu (Konya) | `era5l_r046_c070` | `37.9, 32.5` | `-3.6990` | `2.8895` | 0 |
| Doğu Anadolu (Erzurum) | `era5l_r026_c158` | `39.9, 41.3` | `-4.4496` | `1.9649` | 0 |
| Güneydoğu (Şanlıurfa) | `era5l_r053_c133` | `37.2, 38.8` | `-3.2734` | `1.2297` | 0 |

## 2. Ulusal Pencere Kapsamı (8.613 Aday / 8.258 Uygun / 355 Hariç)

- Her 6 pencere için (`SPI-1`, `SPI-3`, `SPI-6`, `SPI-9`, `SPI-12`, `SPI-24`):
  - **Referans dönemi (`1991–2020`, `IN_SAMPLE_CLIMATOLOGY`):** `2.972.880` geçerli SPI değeri (`8.258 × 360`), `0` eksik.
  - **Değerlendirme dönemi (`2021–2025`, `OUT_OF_REFERENCE_APPLICATION`):** `495.480` geçerli SPI değeri (`8.258 × 60`), `0` eksik.
  - **Warm-up dönemi (`1989–1990`):** Yalnız rolling pencere bağlamı için kullanılır; SPI değerlendirmesi üretilmez.
  - **Hariç tutulan 355 hücre:** `284` kıyı/deniz maskeli (`COASTAL_MASKED`) + `71` iç su/kara maskeli (`MISSING_LAND_DATA`).

## 3. Bilimsel Sınırlar
- `official_drought_declaration=false`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `forecast_active=false`.
- 2021–2025 değerlendirmesi dondurulmuş klimatoloji parametrelerinin sızıntısız uygulanmasıdır; tahmin veya ML doğrulaması değildir.
