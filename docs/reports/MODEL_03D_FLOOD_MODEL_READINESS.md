# AFET360 — MODEL-03D: Sel/Taşkın Model Yeterlilik Değerlendirmesi ve Ayrıştırılmış GloFAS Pilotu

- **Tarih:** 1 Ocak 2027
- **Ulusal `FL-P1..P4` Kapısı:** **`OPERATIONAL_BLOCKED`** (`supervised_training_permitted=false`)
- **Ayrıştırılmış Araştırma Pilotu:** **`FL_GLOFAS_PILOT_RESEARCH_ARTIFACT`** (`fl-glofas-pilot-20270101T142303Z-bbe564f4`)
- **Bilimsel Etiketler:** `NOT_CALIBRATED` · `forecast_active=false` · `official_warning=false` · `validated_inundation_prediction=false` · `glofas_is_model_reanalysis_not_gauge=true` · `lightgbm_blocked=true`

---

## 1. `FL3-ADEQ-01..05` Kriterlerinin Gerçek Yeni Verilerle Yeniden Hesaplanması

| Kriter | Eşik | MODEL-03D Gözlemlenen Durum | Sonuç |
| --- | --- | --- | :-: |
| **`FL3-ADEQ-01`** | `>= 300` bağımsız ulusal kanonik olay | `1` yeni doğrulanmış sınır aşan CEMS olayı (`EMSR868`, `783` poligon) + `61` lisans engelli kaba DFO kaydı (`<< 300`) | **FAIL (Bloklayıcı)** |
| **`FL3-ADEQ-02`** | Ulusal `> 0` doğrulanmış negatif & bilinen kapsam | **Pilot İlerleme:** `EMSR868` içinde `1.637,7289 km²` doğrulanmış AOI kapsamı; **ulusal kapsam hâlâ `UNKNOWN`** | **FAIL (Bloklayıcı)** |
| **`FL3-ADEQ-03`** | `>= %50` yüksek çözünürlüklü ayak izi | `1/65 (~%1,5)` kesin vektör ayak izi (`EMSR868`), `61/65` DFO kaba poligon | **FAIL (Bloklayıcı)** |
| **`FL3-ADEQ-04`** | `>= %25` çapraz kaynak bağımsız doğrulama | `%0,0` (DSİ/AFAD/MGM bağımsız doğrulama yok) | **FAIL (Bloklayıcı)** |
| **`FL3-ADEQ-05`** | Ulusal olay zamanına hizalı hidrometeoroloji | **Kısmi İlerleme:** `4/4` pilotta `1997–2025` GloFAS v4 reanalizi edinildi; ulusal günlük ERA5 `run-loop` devam ediyor, DSİ AGİ = `0` | **FAIL (Bloklayıcı)** |

---

## 2. Ürün Bazlı Ayrı Değerlendirme (`FL-P1..P4`)

| Ürün | Durum | Gerekçe |
| --- | --- | --- |
| **`FL-P1` Statik Taşkın Duyarlılığı (ML)** | **`OPERATIONAL_BLOCKED`** | `1` sınır aşan CEMS olayı ile ulusal denetimli ML eğitilemez (`FL3-ADEQ-01..04` FAIL). |
| **`FL-P2` Dinamik Taşkın Oluşumu (ML)** | **`OPERATIONAL_BLOCKED`** | Ulusal günlük ERA5 `run-loop` tamamlanmadı; çok-olaylı kesin ayak izi envanteri eksik. |
| **`FL-P3` Akım / Debi Modeli** | **`OPERATIONAL_BLOCKED`** | `0` DSİ AGİ gözlemi; GloFAS v4 hidrolojik model reanalizidir, yer ölçümü değildir. |
| **`FL-P4` Fiziksel Su Basması Simülasyonu** | **`OPERATIONAL_BLOCKED`** | Copernicus GLO-30 `30 m` DSM'dir (çıplak zemin kentsel DTM değil); nehir kesiti/batimetri ve Manning `n` yok. |
| **`FL_GLOFAS_PILOT_RESEARCH_ARTIFACT`** | **`COMPLETED_SEPARATED_RESEARCH_PILOT`** | Yalnız `4` FL-1 pilotunda `1997–2025` GloFAS v4 günlük debi öngörülebilirlik araştırması (`FL-P3` veya gerçek taşkın gözlemi değildir). |

---

## 3. Ayrıştırılmış GloFAS v4 Akım Araştırma Pilotu (`fl-glofas-pilot-20270101T142303Z-bbe564f4`)

- **Kronolojik Ayrım (`7` gün embargo, `test` model seçiminde HİÇ kullanılmadı):**
  - Eğitim: `1997-01-01..2015-12-31` (`6.932` / `6.930` gün), Doğrulama: `2016-01-08..2020-12-31` (`1.820` gün), Bağımsız Test: `2021-01-08..2025-12-31` (`1.819` gün).
- **Sonuçlar (`6 / 8` pilot-vade çiftinde AR Ridge hem Persistence hem Seasonal Climatology referanslarını geçti; `2 / 8` `BASELINE_NOT_BEATEN`):**

| Pilot Havza | Vade | Val-Seçili `α` | Test AR Ridge RMSE (`m³/s`) | Persistence RMSE (`m³/s`) | Climatology RMSE (`m³/s`) | Test `NSE` | `P95` Aşım `CSI` | Durum |
| --- | :-: | :-: | ---: | ---: | ---: | ---: | ---: | --- |
| `pilot-01-western-black-sea` | `1g` | `10.0` | **`0,6785`** | `0,7585` | `2,9852` | `0,9720` | `0,7647` | `TRAINED_RESEARCH_PILOT_ONLY` |
| `pilot-01-western-black-sea` | `3g` | `10.0` | **`1,5317`** | `1,6870` | `2,9852` | `0,8573` | `0,5393` | `TRAINED_RESEARCH_PILOT_ONLY` |
| `pilot-02-meric-ergene` | `1g` | `1.0` | `40,9373` | **`24,6869`** | `83,8584` | `0,7297` | `0,6190` | **`BASELINE_NOT_BEATEN`** |
| `pilot-02-meric-ergene` | `3g` | `10.0` | `53,8522` | **`51,4554`** | `83,8584` | `0,5323` | `0,2500` | **`BASELINE_NOT_BEATEN`** |
| `pilot-03-western-mediterranean` | `1g` | `50.0` | **`6,8460`** | `7,5070` | `18,8448` | `0,8518` | `0,6591` | `TRAINED_RESEARCH_PILOT_ONLY` |
| `pilot-03-western-mediterranean` | `3g` | `50.0` | **`12,5651`** | `13,9485` | `18,8448` | `0,5008` | `0,2157` | `TRAINED_RESEARCH_PILOT_ONLY` |
| `pilot-04-lower-seyhan` *(Holdout)* | `1g` | `10.0` | **`3,5611`** | `4,1141` | `34,9843` | `0,9769` | `0,7692` | `TRAINED_RESEARCH_PILOT_ONLY` |
| `pilot-04-lower-seyhan` *(Holdout)* | `3g` | `10.0` | **`8,4855`** | `8,8915` | `34,9843` | `0,8688` | `0,2222` | `TRAINED_RESEARCH_PILOT_ONLY` |

- **Artifact ve Parite:** `fl_glofas_pilot_ar_ridge.npz` (`22.989 B`, pickle-free, SHA-256 `7f15ca7db5e35062ffddc8943616dbf051834c7647506156ed607a20069918ca`), reload parite farkı **`0.0`** (`<= 1e-6`), süre `0,407 s`, Peak OS RSS `51,555 MiB`.
