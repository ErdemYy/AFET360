# AFET360 — MODEL-01R Ortak Ulusal Arazi Özellikleri ve Seam QA Raporu

**Tarih:** 30 Aralık 2026  
**Dal / Worktree:** `antigravity/model01-national-shared-data` · `AFET360-Model-01` (PR #73)  
**Kayıt Şeması:** `afet360.shared_terrain_registry.v1` (`.local/research/shared_dem/shared_terrain_registry.json`)  
**Depolama Politikası:** Tüm rasterlar yalnızca `.local/` altında tutulur; **Git veya PostgreSQL `BYTEA` içinde saklanmaz (`stored_in_git_or_bytea=false`)**.

---

## 1. Mevcut Türetilmiş Rasterların Korunumu ve Yeni Ortak Üretim

- **Yeniden Kullanılan Mevcut Türev Envanteri (`0 B` silme/yeniden indirme):**
  - Farklı afet çalışma alanlarında önceden üretilmiş **`139`** doğrulanmış arazi türev dosyası (`2.857.557.715 B` / `2.725,18 MiB`) korunmuştur.
- **Yeni Ortak Ulusal 6-Bantlı 30 m Arazi Yığınları (`106 / 106` Doğrulanmış GLO-30 Paftası):**
  - İşlenen pafta sayısı: **`106 / 118`** (`%89,83` ulusal ayak izi; `65/81` il tam, `14/81` kısmi).
  - Üretilen kompakt `int16` ölçekli, `512×512` tiled, `DEFLATE (predictor=2)` GeoTIFF yığını: **`106` dosya**, toplam **`9.197.782.662 B`** (`8.771,69 MiB` / `8,57 GiB`), her biri streaming SHA-256 doğrulamalı.
  - Kaynak tüketimi: CPU-only `<= 2` thread, süre **`1.883,43 sn` (`31,39 dk`)**, OS Peak RSS **`1.686,46 MiB <= 2.048 MiB (2 GiB)`**, işlem sonrası boş disk **`47,38 GiB >= 5,0 GiB`**.

---

## 2. Üretilen Ortak Arazi Özellikleri ve Bilimsel Yöntemler

| Bant / Özellik | Yöntem & Birim | Ölçekleme / NoData | 106 Pafta Gerçek Özet |
| --- | --- | --- | --- |
| **Yükselti (`Elevation`)** | Ham Copernicus DEM GLO-30 (`m`, `EGM2008`) | Kaynak `float32` | Min `-91,20 m` · Maks `4.063,59 m` *(Ağrı Dağı `N39E044` eksik `12` paftadadır)* |
| **Bant 1 — Eğim (`Slope`)** | Horn (1981) `3×3` geodezik `dx(lat), dy` (`°`) | `×100` (`int16`, `-32768`) | Pafta ortalamaları ort.: `8,812°` (maks pafta ort.: `22,224°`) |
| **Bant 2 — Bakı (`Aspect`)** | Horn (1981) saat yönünde kuzeyden `0–360°` (düz `<1e-4°` → `NaN`) | `×10` (`int16`, `-32768`) | Düz yüzeyler güvenli şekilde maskelendi |
| **Bant 3 — Profil Eğriliği** | Zevenbergen & Thorne (1987), `1/m` (düz → `NaN`) | `×10^5` (`int16`, `-32768`) | Düz yüzey sıfıra bölme korumalı |
| **Bant 4 — Plan Eğriliği** | Zevenbergen & Thorne (1987), `1/m` (düz → `NaN`) | `×10^5` (`int16`, `-32768`) | Düz yüzey sıfıra bölme korumalı |
| **Bant 5 — TRI / Engebelilik** | Riley et al. (1999) Terrain Ruggedness Index (`m`) | `×10` (`int16`, `-32768`) | Pafta ortalamaları ort.: `11,826 m` |
| **Bant 6 — Hidrolojik Özellik (`TWI_local`)** | Pafta-yerel yakınsama + yerel Topografik Islaklık İndeksi (`TILE_LOCAL_HYDRO_PROXY`) | `×100` (`int16`, `-32768`) | Pafta ortalamaları ort.: `7,787` |

> [!IMPORTANT]
> **Hidrolojik Özellik Bilimsel Sınırı:** Pafta bazlı sınırlı bellekli üretimde üretilen `TWI_local` ve yerel çukur (pit) göstergesi `TILE_LOCAL_HYDRO_PROXY` kapsamındadır. Havza ölçeğinde gerçek akış birikimi (flow accumulation) ve `HAND` (Height Above Nearest Drainage) için çok-paftalı hidrolojik koşullandırma (depression filling / breaching) gerekir ve ayrı işlem adımı olarak raporlanır.

---

## 3. Pafta Sınırı (Seam) ve NoData Kenar Denetimi

- **1-Piksel Komşu Halo Birleştirme:** Tüm `106` paftanın `424` kenarından **`358 / 424` (`%84,43`)** kenarı gerçek komşu GLO-30 paftasının sınır satır/sütunundan okunan 1-piksel halo ile hesaplanmıştır. Bu sayede iç pafta sınırlarında türev (eğim/eğrilik/TRI) yapay kenar sıçraması engellenmiştir. Kalan `66` kenar, Türkiye dış sınırı, deniz kenarı veya eksik `DEM-BATCH-4` (`12` pafta) çevre kenarlarıdır.
- **Kenar NoData Denetimi:** `106` paftanın tamamında 1-piksel çevre halkasında toplam **`0` NoData kenar pikseli** (`total_edge_nodata_pixels = 0`).
- **Kenar vs İç Eğim Farkı:** Paftalar arası ortalama mutlak kenar–iç eğim farkı `1,4753°` (maks `5,0843°`; doğal kıyı/dağ sırtı değişimini yansıtır).

---

## 4. Sekiz Afet İçin Ortak Arazi Kayıt Sistemi (`hazard_consumers`)

Ortak kayıt defteri (`.local/research/shared_dem/shared_terrain_registry.json`) aşağıdaki `8` afetin salt okunur ortak kullanımına hazır hâle getirilmiştir:
1. **Orman yangını** (`wildfire` — eğim/bakı/engebelilik/yükselti)
2. **Heyelan** (`landslide` — eğim, profil/plan eğriliği, TRI, `TWI_local`)
3. **Sel ve taşkın** (`flood` — `TWI_local` proxy, eğim, yükselti; tam havza HAND ayrı adım)
4. **Çığ** (`avalanche` — `28°–55°` eğim, bakı, eğrilik, TRI)
5. **Meteoroloji** (`meteorology` — yükselti lapse-rate & orografik bağlam)
6. **Kuraklık** (`drought` — havza yükselti/eğim bağlamı)
7. **Deprem** (`earthquake` — topografik eğim / $V_{S30}$ proxy bağlamı)
8. **Tsunami kıyı topografyası** (`tsunami_coastal_topography` — `28/28` kıyı ili kaba DSM bağlamı)

**Değişmez Bilimsel Uyarı:** DEM edinimi ve ortak arazi türevleri **tek başına** ulusal bilimsel model yeterliliği veya tsunami kıyı su basması (`TS-P3`) doğrulaması **SAĞLAMAZ** (`dem_alone_sufficient_for_national_model=false`, `dem_alone_sufficient_for_tsunami_inundation=false`). Copernicus DEM GLO-30 bir **DSM** (`EGM2008`) ürünüdür, çıplak zemin **DTM** değildir.
