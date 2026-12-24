# AFET360 — DROUGHT-4R Bilimsel ve Teknik Sözleşme QA Raporu

**Faz:** DROUGHT-4R (PR #36 Üzerinde Sertleştirme)  
**Tarih:** 2026-12-24  
**Önceki Checkpoint (V1):** `9fefa5ceeb6ff1735cdcb5b81332185edaae37c8` (CI `51603675413` PASS)  
**Yeni Dış Veri Transferi:** **`0 B`** (V1 artifact'ları silinmeden/üzerine yazılmadan korundu)  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

---

## 1. Yedi Alan Ayrımı ve Çift Paydalı Aralık 2025 Şiddet Yüzdeleri (Önce / Sonra)

V1'de yüzdeler `valid_data_area_km2` (`771.766,61 km²`, 33 sabit serili hücre dâhil) üzerinden bölünmüştü. DROUGHT-4R ile 7 alan ayrı ayrı hesaplandı:
- `total_target_area_km2`: **`780.043,45 km²`** (`8.613` kesişen hücre)
- `reference_eligible_area_km2` = `observation_valid_area_km2`: **`771.766,61 km²`** (`8.258` veri uygun hücre)
- `index_valid_area_km2` = `classified_area_km2`: **`768.576,28 km²`** (`8.225` SSMI-fit uygun hücre)
- `constant_rejected_area_km2`: **`3.190,33 km²`** (`33` sabit serili hücre)
- `unclassified_area_km2`: **`11.467,17 km²`** (kuraklık olmayan alan olarak **sayılmaz**)

| Pencere | V1 (`P20 / P10 / P05`) | V2 Toplam Hedef Alan % (`780.043 km²`) | V2 Sınıflandırılabilir Alan % (`768.576 km²`) |
|---|---|---|---|
| **SSMI-1** | `%48,73 / %25,23 / %14,95` | **`%48,21 / %24,96 / %14,79`** | **`%48,93 / %25,33 / %15,01`** |
| **SSMI-3** | `%52,74 / %30,00 / %21,78` | **`%52,18 / %29,68 / %21,55`** | **`%52,96 / %30,13 / %21,87`** |
| **SSMI-6** | `%72,63 / %50,32 / %39,18` | **`%71,86 / %49,79 / %38,76`** | **`%72,93 / %50,53 / %39,34`** |
| **SSMI-12** | `%65,23 / %37,23 / %26,32` | **`%64,53 / %36,84 / %26,04`** | **`%65,50 / %37,39 / %26,43`** |

---

## 2. Katman Maskeleri, `1.935` Negatif `swvl1` Dağılımı ve Donmuş Toprak Bağlamı

- **`1.935` Negatif `swvl1` Dağılımı:**
  - **Türkiye içi (`1989–2020` ref): `0`** · **Türkiye içi (`2021–2025` eval): `0`** (Türkiye sınırları içinde tek bir negatif `swvl1` değeri yoktur!)
  - **Türkiye dışı BBOX (`1989–2020` ref): `833`** · **Türkiye dışı BBOX (`2021–2025` eval): `1.102`**.
- **Bağımsız Katman Maskeleri:** `swvl1`, `swvl2`, `swvl3`, `swvl4` ve `root_zone_0_100cm` bağımsız değerlendirildi (`8.258` geçerli hücre / `771.766,61 km²`).
- **Donmuş Toprak Bağlamı:** `stl1` bayrağı yalnızca `swvl1` için **`SURFACE_SOIL_TEMPERATURE_CONTEXT_VIA_STL1`** olarak ayrıldı; `swvl2..4` doğrudan donmuş toprak durumu **`DIRECT_SUBSURFACE_FREEZE_NOT_AVAILABLE`** olarak işaretlendi.

---

## 3. Ampirik SSMI Kuyruk Statüleri ve Float64 Artifact Round-Trip QA

- **Kuyruk Statü Kodları (`status_matrix`):** `IN_REFERENCE_SUPPORT`, `TIE`, `BELOW_REFERENCE_MIN`, `ABOVE_REFERENCE_MAX`, `INSUFFICIENT_SAMPLE`, `CONSTANT_SERIES` açıkça persist edildi. `N=30` için `-2,8794` (`r=0,5`) referans dışı ampirik sınır değeridir, kalibre edilmiş `%0,2` dönüş olasılığı değildir.
- **Float64 Round-Trip QA (`era5_land_ssmi_rootzone_1991_2020_v2_params.npz`):**
  - `canonical_sha_before` = `canonical_sha_after_reload` = `a2170a18105339ec452d36a65a2bc88bbca2f27c1f88cff3b19f49fc79aa5a98` (**exact match = `True`**)
  - `fitted_v2_npz_file_sha256`: `0a8f3d158313ef097bcd7fcc640248ecfb723719e3de126a77e59d592433e977`
  - `max_ssmi12_abs_diff_after_reload`: **`0,0`** → **`PASS`**
- **Kapsamlı Method Fingerprint:** QC, kök bölgesi, kayan ortalama, fitting, evaluation, normal dönüşüm ve sabitlerin tamamını kapsar (`method_artifact_v2_sha256 = 43b6ae1f...49756`).
- **Yeniden Kullanılabilir L1 / L4 ve Bölgesel Zaman Serileri:** `l1_v2_params_sha256` (`36ecf075...7ca`), `l4_v2_params_sha256` (`07983526...ec37`) ve 81 il + 115 havza tam 444 aylık çift yöntem + aylık geçerli alan serileri (`drought4r_regional_ssmi_timeseries.npz`, SHA-256 `ba806ad2...722`) oluşturuldu.

---

## 4. Sabit Referans Gecikmeli (Fixed-Reference-Lag) Değerlendirme (`8.225` Ortak Hücre)

| Çift | Ref. Seçilen Lag | Ref. $r$ | **Eval $r$ (Sabit Ref. Lag'da)** | Nominal Fisher-z %95 GA | Keşifsel Eval-En İyi Lag ($r$) |
|---|---:|---:|---:|---|---|
| `SPI-1 → L1 SSMI-1` | `0m` | `0,7703` | **`0,7446`** (`n=60`) | `[0,6051, 0,8398]` | `0m` (`0,7446`) |
| `SPI-3 → RZ SSMI-3` | `1m` | `0,7229` | **`0,7645`** (`n=59`) | `[0,6322, 0,8535]` | `1m` (`0,7645`) |
| `SPEI-6 → RZ SSMI-6` | `1m` | `0,8217` | **`0,8791`** (`n=59`) | `[0,8040, 0,9266]` | `2m` (`0,8909`) |
| `SPEI-12 → RZ SSMI-12` | `1m` | `0,8647` | **`0,9026`** (`n=59`) | `[0,8409, 0,9411]` | `2m` (`0,9265`) |
| `SPEI-12 → L4 SSMI-12` | `7m` | `0,8040` | **`0,7991`** (`n=53`) | `[0,6745, 0,8794]` | `5m` (`0,8166`) |

- Aylık otokorelasyon nedeniyle GA nominaldir ve sonuçlar keşifseldir (`attribution_claim = false`, `shared_ecmwf_forcing_limitation = true`).
- **Performans:** `54,62 s`, OS Peak RSS `1.650,24 MiB <= 2 GiB`, Traced `1.514,10 MiB`, Disk `179,22 MiB <= 2 GiB`.
