# AFET360 — DROUGHT-3R Bilimsel ve Teknik Sözleşme QA Raporu

**Faz:** DROUGHT-3R (PR #35 Üzerinde Sertleştirme)  
**Tarih:** 2026-12-24  
**Önceki Checkpoint (V1):** `dc1edfc842e2af4c9c9f53e5bf9399d39d81846c` (CI `51595062497` PASS)  
**Yeni Araştırma Baseline:** `ERA5_LAND_MONTHLY_SPEI_FAO56_APPROX_1991_2020_V2` (V1 artifact'ları silinmeden/üzerine yazılmadan korundu)  
**Yeni Dış Veri Transferi:** **`0 B`**  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

---

## 1. Tespit Edilen Kök Nedenler ve Uygulanan Düzeltmeler

| # | Alan | V1'de Tespit Edilen Kök Neden | DROUGHT-3R (V2) Düzeltmesi |
|---|---|---|---|
| 1 | **Referans / Değerlendirme Sızıntısı** | `joint_valid_444` tüm 444 ayı ve yardımcı `e`/`pev`/`ssr` değişkenlerini birleştirerek fitting maskesi seçiyordu. | Statik coğrafya, `1989–2020` warm-up+ref (`fao56_ref_valid_2d`, yalnızca 8 FAO-56 girdisi), `2021–2025` eval erişilebilirliği ve Thornthwaite (`tp`+`t2m`) maskeleri tamamen ayrıldı. `2021–2025` veya `e`/`pev` mutasyonu referans hücrelerini, parametreleri ve hash'i **değiştirmez** (regresyon testi eklendi). |
| 2 | **Provenance ve Hash Zinciri** | `t2m` SHA-256'sı manifestlere eklenmemişti; `et0_method_artifact_sha256` yalnızca `method_id\|grid_fp` hash'iydi; fitted NPZ dosya hash'i ile içerik hash'i ve eval-only ile combined arşiv hash'i ayrı değildi. | `t2m` SHA-256'sı DR1 manifestinden doğrulanıp ref/eval manifestlerine eklendi; `compute_et0_method_artifact_fingerprint()` kod+formül+sabit+birim+girdi SHA-256'sı üretir; 9 ayrı hash (`reference_input`, `et0_method`, `et0_impl_code`, `canonical_param_content`, `fitted_param_npz_file`, `evaluation_input`, `evaluation_result_only`, `combined_archive`, `regional_timeseries_npz`) ayrı raporlandı. |
| 3 | **NetCDF Okuyucu ve SPI V2 Parity** | Grup A `t2m` ve Grup B çıplak `h5py` okuması yapıyordu; SPI V2 ile karşılaştırma öncesi `cell_id`/grid/`YYYY-MM` parity zorlanmıyordu. | `_read_verified_nc_vars()` (SHA-256, CF time/calendar, UTC, `scale_factor`/`add_offset`, `_FillValue`/`missing_value`, shape, monotonicity, `grid_fingerprint` ve `RepairEvidenceRecord` known-issue guard) + SPI V2 `ym`/`cell_id`/`grid_fingerprint` parity zorunluluğu eklendi. |
| 4 | **ET0 Fiziksel QC** | Kış aylarındaki negatif `ET0` (`5.347` hücre-ay, `%0,146`) sessizce `D = P - ET0` hesabına geçiyordu; `d2m > t2m` sayılmıyordu. | Negatif `ET0`, `ssrd < 0`, `d2m > t2m + 0,5 °C` ve nonfinite değerler açık `qc_flags` ile sayılır ve `NaN` olarak maskelenir. `G=0` politikasının tek başına strict-as-of vermediği açıkça işaretlendi. |
| 5 | **SPEI Metodoloji CDF İşareti & Dağılım QA** | `DROUGHT_3_SPEI_METHODOLOGY_REPORT.md` içindeki LaTeX CDF denkleminde işaret yazım hatası vardı (kod doğruydu); SciPy kontrolü aynı parametre aktarımını gösteriyordu. | Metodoloji raporu CDF işareti $F(x) = 1/(1 + \exp(\frac{1}{\kappa}\ln y))$ olarak düzeltildi. İzole ortamda (`scipy==1.15.2`, `production_deps_modified=false`) bağımsız Hosking (1990) ascending-PWM rejim QA'sı çalıştırıldı: sağ-çarpık (`2,13e-14`), sol-çarpık (`7,82e-14`) ve simetrik (`7,11e-15`) tüm rejimler **PASS**; R `SPEI`/`lmomco` = `NOT_RUN`. |
| 6 | **Out-of-Support (8 Kategori)** | Yalnızca toplam OOS sayısı veriliyordu (`2.695`). | 8 kategori (`ref_lower`, `ref_upper`, `eval_lower`, `eval_upper`, `lower_clip`, `upper_clip`, `missing_input`, `failed_fit_withheld`) + mevsimsel (`JJA %51,4`) ve il bazlı coğrafi OOS dağılımı eklendi. |
| 7 | **Bölgesel Aggregation Ayrımı** | V1 motoru bölgesel `D`'den fit edip (`AGGREGATED_WATER_BALANCE_SPEI`) raporda `CELL_SPEI_AREA_WEIGHTED_SUMMARY` etiketi kullanmıştı; yalnızca Aralık 2025 ve min kaydedilmişti. | 81 il ve 115 HydroBASINS EU L6 için **her iki yöntem tamamen ayrı** hesaplandı ve tam 444 aylık SPEI-12 serileri (`drought3r_regional_spei_timeseries.npz`) + ulusal 6 pencere çift yöntem kıyası üretildi. |

---

## 2. Önce (V1) / Sonra (V2) Karşılaştırması ve 8 Kategorili OOS Muhasebesi

Negatif kış `ET0` maskelemesi (`5.347` hücre-ay) sonrası 6 pencerede toplam OOS `2.695` → **`2.698`** oldu; yüksek rakımlı soğuk kış hücrelerinde `n < 24` olan fitler dürüstçe `failed_fits` olarak alıkondu:

| Pencere | Başarılı / Başarısız Fit | Ref Lower OOS | Ref Upper OOS | Eval Lower OOS | Eval Upper OOS | Lower / Upper Clip | Missing Input | Failed-Fit Withheld | Toplam OOS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **SPEI-1** | 98.931 / 165 | 108 | 0 | 1.245 | 24 | 151 / 21 | 5.046 | 1.391 | **1.377** |
| **SPEI-3** | 98.760 / 336 | 11 | 0 | 582 | 55 | 149 / 53 | 10.542 | 2.745 | **648** |
| **SPEI-6** | 98.505 / 591 | 0 | 5 | 469 | 28 | 207 / 33 | 18.762 | 4.761 | **502** |
| **SPEI-9** | 98.250 / 846 | 0 | 0 | 86 | 0 | 29 / 8 | 26.982 | 6.777 | **86** |
| **SPEI-12** | 98.075 / 1.021 | 0 | 0 | 43 | 16 | 21 / 13 | 32.861 | 8.096 | **59** |
| **SPEI-24** | 97.823 / 1.273 | 0 | 0 | 26 | 0 | 24 / 0 | 41.951 | 9.953 | **26** |
| **Toplam** | — | **119** | **5** | **2.451** | **123** | **581 / 128** | — | — | **2.698** |

- **Mevsimsel OOS Dağılımı:** `JJA: 1.388` (`%51,4`), `SON: 636` (`%23,6`), `MAM: 550` (`%20,4`), `DJF: 124` (`%4,6`).
- **Coğrafi OOS Yoğunluğu (İlk 5 İl):** Mardin (`286`), Batman (`261`), Diyarbakır (`204`), Şırnak (`167`), Siirt (`160`).
- **Yorum:** Destek dışı gözlemlerin `%90,8`'i (`2.451 / 2.698`) 2021–2025 aşırı sıcak/kuru koşullarında 1991–2020 alt destek sınırının ($x \le \gamma$) altına düşen gözlemlerdir; hiçbiri normal nem veya `0` SPEI olarak kodlanmamış, açıkça `NaN` tutulmuştur.

---

## 3. Çift Bölgesel Aggregation Gerçek Fark Kanıtı (Aralık 2025 SPEI-12)

| Varlık | `CELL_SPEI_AREA_WEIGHTED_SUMMARY` | `AGGREGATED_WATER_BALANCE_SPEI` | 2021–2025 Maks. Mutlak Fark |
|---|---:|---:|---:|
| **Ulusal Türkiye (SPEI-12)** | `-1,7550` | `-2,1878` | `0,4328` (Ara 2025) |
| **Ulusal Türkiye (SPEI-24)** | `-1,5506` | `-2,3681` | `0,8175` (Ara 2025) |
| **TR-01 Adana** | `-2,3193` | `-2,3395` | `0,1567` |
| **TR-06 Ankara** | `-1,6150` | `-1,6534` | `0,0945` |
| **TR-07 Antalya** | `-2,1919` | `-2,1332` | `0,2388` |
| **TR-08 Artvin** | `-0,7741` | `-0,8706` | **`0,8792`** |
| **TR-10 Balıkesir** | `-2,6248` | `-2,8573` | `0,2325` |

---

## 4. Gerçek V2 Artifact Hash Zinciri ve Performans

- `reference_input_manifest_sha256`: `2b1e7577b04cd0d6c8faec84d487e4cc13461084ab724fd47677807462597136`
- `et0_method_artifact_sha256`: `42b5596c25a16312c623263b8ce1acbea1fa5987795e012ecb9a5a21743229dc`
- `et0_implementation_code_sha256`: `3bee4e34cc047bbf8a260c2cc13c3ce08a6b925352611dad4af74a621aa2fc50`
- `canonical_parameter_content_sha256`: `32f90b68043e5d26146d52b337678fa184b26a0a8dd0fa72e58251a85422a71a`
- `fitted_parameter_npz_file_sha256`: `0f877dcc34c3f9237a6c75b95ae4e17d7ea3ee0bc8ddfbd6535869bd1a73d415`
- `evaluation_input_manifest_sha256`: `4672958887372c0c5db6a4ba3a2447c98e90b247bb458df1c5a8eeea72a8b5d0`
- `evaluation_result_only_sha256`: `6334da8f36ffe0dc26630558fd2c4944a05058250f17b17ab3e42fadd7d929b0`
- `combined_archive_sha256`: `52b6c33b2055bc6caab492611f23106a2bef8b586d1fb498635ed4fe8e44eda8`
- `regional_timeseries_npz_sha256`: `650e2bb43401ab2aa5d55660c21638fdc37cdfabf0c5e1a087a52fa69bf67e70`
- **Performans:** `95,47 s` toplam (`45,09 s` SPEI fit+eval), OS Peak RSS `1.585,20 MiB <= 2 GiB`, Python Traced `1.446,12 MiB`, Disk `285,77 MiB <= 3 GiB`.
