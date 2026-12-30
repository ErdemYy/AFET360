# AFET360 — MODEL-01R Ulusal Copernicus DEM GLO-30 Kapsam ve QA Raporu

**Tarih:** 30 Aralık 2026  
**Dal / Worktree:** `antigravity/model01-national-shared-data` · `AFET360-Model-01` (PR #73)  
**Kaynak Ürün:** Copernicus DEM GLO-30 Public (AWS Open Data, anonim HTTPS, `verify=True`, Copernicus Open License, TanDEM-X `2011–2015`)  
**Edinim Statüsü:** **`PARTIAL_BUDGET_CAP_REACHED_1_6_GIB`** (`106 / 118` doğrulanmış pafta; kesin `1,6 GiB` tavanında temiz duruş, kullanıcı onayı olmadan bütçe artırılmadı ve GLO-90'a düşülmedi)

---

## 1. Başlangıç Envanteri ve Mevcut 63 Paftanın SHA-256 Doğrulaması

Eksik pafta edinimine geçilmeden önce tüm `AFET360*\.local\` çalışma alanlarındaki ham Copernicus DEM GLO-30 dosyaları streaming SHA-256 ve tam raster QA ile doğrulandı:

- **Türkiye 81 İl İçin Gerekli Toplam Benzersiz `1°×1°` Pafta:** **`118`** (`geoBoundaries ADM1 TUR` gerçek geometrik kesişimi)
- **Başlangıçta Mevcut ve Doğrulanan Benzersiz Pafta:** **`63 / 118`** (`%53,39`, tüm `63/63` pafta CRS/çözünürlük/extent/NoData/yükselti QA PASS)
- **Tespit Edilen Mükerrer (Duplicate) Paftalar (`4` pafta, `125.892.324 B` / `120,06 MiB` fazlalık — yeniden indirme `0 B`):**
  - `N36E030` (`2` kopya, `identical_sha256=true`, `76020622c84ebf9e...`, `20.966.560 B`)
  - `N36E035` (`2` kopya, `identical_sha256=true`, `2ccaef2baaf1de9e...`, `18.670.924 B`)
  - `N37E035` (`2` kopya, `identical_sha256=true`, `75eaf216345f5aaf...`, `44.305.648 B`)
  - `N41E034` (`2` kopya, `identical_sha256=true`, `28a4877dc11522f3...`, `41.949.192 B`)
- **Başlangıç 81 İl Kapsamı:** `18` tam, `50` kısmi, `13` paftasız il.

---

## 2. İlk Pafta Smoke Kapısı ve `DEM-BATCH-1..4` Kontrollü Edinimi

- **Smoke Acquisition & Gerçek Dosya QA Kapısı (`N37E031`, `DEM-BATCH-1`):**
  - HTTP `206 Partial Content` (`Range: bytes=0-65535`, `65.536 B`), `tls_verified=true`, `is_tiff_magic=true`.
  - Tam pafta indirme (`39.232.588 B`), SHA-256 `c41edff63b2d88dc081ade452cf1662a8861367bb83702bc0b417f47e96dfb21`, `full_tile_qa_passed=true` (`EPSG:4326`, `3600×3600`, `1/3600°`, `0` NaN/Inf).
- **Kesin Bütçe ve Disk Koruması:**
  - Yeni DEM transfer üst sınırı: **`1,6000 GiB` (`1.717.986.918 B`)**.
  - Gerçekleşen yeni DEM transferi: **`1.716.947.903 B` (`1,5990 GiB`)** (`within_1_6_gib_cap=true`, `retry_and_failed_bytes=0 B`).
  - Durma nedeni: `BUDGET_CAP_WOULD_EXCEED before N37E040: content_length=39984802 > remaining=1039015` (İç ve Doğu Anadolu %100 kara paftalarının ortalama boyutu `~39,93 MiB/pafta` olduğu için kıyı paftaları dahil eski `26,75 MiB/pafta` ortalamasından yüksektir).
  - Minimum boş disk koruması (`>= 5,0 GiB`): işlem sonunda **`56,33 GiB`** boş disk (`guard_passed=true`).
  - **GLO-90 Fallback:** **`YAPILMADI`** (`glo90_fallback_allowed=false`).

| Paket ID | Bölge / Boylam Bandı | Planlanan Eksik | İndirilen & Doğrulanan | Gerçek Transfer (B / MiB) | Durum |
| --- | --- | ---: | ---: | ---: | --- |
| `DEM-BATCH-1` | Batı-Orta & Trakya (`E026–E031`) | `11` | **`11 / 11`** | `446.662.579 B` (`425,97 MiB`) | **`VERIFIED_COMPLETE`** |
| `DEM-BATCH-2` | İç Anadolu (`E032–E035`) | `15` | **`15 / 15`** | `588.277.109 B` (`561,02 MiB`) | **`VERIFIED_COMPLETE`** |
| `DEM-BATCH-3` | Orta-Doğu Anadolu (`E036–E039`) | `15` | **`15 / 15`** | `600.362.550 B` (`572,55 MiB`) | **`VERIFIED_COMPLETE`** |
| `DEM-BATCH-4` | Doğu & Güneydoğu (`E040–E044`) | `14` | **`2 / 14`** | `81.580.129 B` (`77,80 MiB`) | **`PARTIAL_BUDGET_CAP`** |
| Smoke Probe | `N37E031` Range `0-65535` | — | — | `65.536 B` (`0,06 MiB`) | **`PASS`** |
| **Toplam** | **Yeni GLO-30 Transferi** | **`55`** | **`43 / 55`** | **`1.716.947.903 B` (`1,5990 GiB`)** | **`<= 1,6000 GiB PASS`** |

- **Kalan `12` Eksik Pafta (`DEM-BATCH-4` — kullanıcı ek `~0,50 GiB` bütçe onayı gerektirir):**
  `N37E040`, `N37E041`, `N37E042`, `N38E040`, `N38E044`, `N39E043`, `N39E044`, `N40E042`, `N40E043`, `N40E044`, `N41E042`, `N41E043`.

---

## 3. Her Paftada Uygulanan Gerçek QA Kapıları (`106 / 106 PASS`)

İndirilen `43` yeni pafta + mevcut `63` benzersiz pafta (**toplam `106` benzersiz GLO-30 paftası**) aşağıdaki kontrollerin tamamından geçmiştir:
- **CRS:** `EPSG:4326` (`WGS84`).
- **Çözünürlük & Boyut:** `3600 × 3600` piksel, `1/3600°` (`~0,00027778°`, ~30 m) — GLO-90 yok.
- **Extent & Geometri:** Beklenen `1° × 1°` pafta sınırıyla `<= 0,01°` tolerans içinde birebir uyum.
- **NoData & Fiziksel Tutarlılık:** `0` NaN/Inf, tüm geçerli yükselti değerleri Türkiye fiziksel aralığında (`-500 m .. +6000 m`).
- **Dikey Datum & Yüzey Ayrımı:** `EGM2008` jeoidi (`EPSG:3855`) ve **DSM (Digital Surface Model)** — çıplak zemin **DTM değildir**; bina ve bitki örtüsü üst yüzeyini içerir.
- **Bütünlük:** Streaming SHA-256 her pafta için hesaplanıp kalıcı deftere (`.local/research/shared_dem/dem_acquisition_ledger.json`) kaydedildi.

---

## 4. Güncellenmiş 81 İl Gerçek Geometrik Kesişim Kapsamı

`geoBoundaries ADM1 TUR` (`81` il) geometrileriyle `106` doğrulanmış pafta yeniden kesiştirilmiştir:

| Kapsam Sınıfı | MODEL-01 Başlangıç | MODEL-01R Sonrası | Değişim |
| --- | ---: | ---: | ---: |
| **Tam Pafta Kapsamlı İl (`%100`)** | `18 / 81` | **`65 / 81`** (`%80,25`) | **`+47` il** |
| **Kısmi Pafta Kapsamlı İl (`>0%, <100%`)** | `50 / 81` | **`14 / 81`** (`%17,28`) | **`-36` il** |
| **Yerel Ham DEM Paftası Olmayan İl (`%0`)** | `13 / 81` | **`2 / 81`** (`%2,47`) | **`-11` il** |
| **Toplam Benzersiz GLO-30 Paftası** | `63 / 118` (`%53,39`) | **`106 / 118`** (`%89,83`) | **`+43` pafta** |

- **Tam Kapsamlı İller (`65 / 81`):** Adana, Adıyaman, Afyonkarahisar, Aksaray, Amasya, Ankara, Antalya, Aydın, Balıkesir, Bartın, Bayburt, Bilecik, Bolu, Burdur, Bursa, Çanakkale, Çankırı, Çorum, Denizli, Düzce, Edirne, Erzincan, Eskişehir, Gaziantep, Giresun, Gümüşhane, Hakkâri, Hatay, Isparta, İstanbul, İzmir, Kahramanmaraş, Karabük, Karaman, Kastamonu, Kayseri, Kilis, Kırıkkale, Kırklareli, Kırşehir, Kocaeli, Konya, Kütahya, Malatya, Manisa, Mersin, Muğla, Muş, Nevşehir, Niğde, Ordu, Osmaniye, Rize, Sakarya, Samsun, Sinop, Sivas, Tekirdağ, Tokat, Trabzon, Tunceli, Uşak, Yalova, Yozgat, Zonguldak.
- **Kısmi Kapsamlı İller (`14 / 81`):** Artvin, Ağrı, Batman, Bingöl, Bitlis, Diyarbakır, Elazığ, Erzurum, Kars, Mardin, Siirt, Van, Şanlıurfa, Şırnak.
- **Paftası Olmayan İller (`2 / 81`):** Ardahan, Iğdır.

---

## 5. Değişmez Bilimsel Sınırlar

- Copernicus DEM GLO-30 bir **DSM** ürünüdür; çıplak zemin **DTM** değildir.
- DEM edinimi tek başına ulusal bilimsel model yeterliliği, 2B kent seli hidrodinamiği (`FL-P3`) veya tsunami kıyı su basması doğrulaması (`TS-P3`) **SAĞLAMAZ**.
- Hiçbir raster Git veya PostgreSQL `BYTEA` içinde saklanmamıştır.
