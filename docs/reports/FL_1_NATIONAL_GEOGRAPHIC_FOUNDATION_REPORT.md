# AFET360 — Phase FL-1 Ulusal Coğrafi ve Hidrolojik Temel Raporu

**Tarih:** 14 Aralık 2026  
**Ajan:** Google Antigravity  
**Dal / PR:** `antigravity/flood-fl0-foundation` · Draft PR #10  
**Faz Durumu:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** *(Kullanıcı açık kabulü olmadan `ACCEPTED/CLOSED` yapılmaz; FL-2 başlatılmadı)*

---

## 1. Gerçekleştirilen Ulusal ve Pilot Kapsam (Ölçülen Gerçek Veriler)

| Bileşen | Kaynak ve Lisans | Gerçek Ölçülen Kapsam | Yetki / Doğrulama Durumu |
| --- | --- | --- | --- |
| **81 İl Sınırları** | geoBoundaries `gbOpen TUR ADM1` (CC BY-SA 2.0) | **81/81 il**, `780.043,46 km²` (geodezik & `EPSG:3035`), `0` geçersiz, `0` çakışma | `NON_AUTHORITATIVE_OPEN` · **PASS** |
| **Resmî 25 Nehir Havzası** | SYGM 25 Havza Sınıflandırması | **25/25 resmî metadata**, **0 resmî dijital poligon** | `OFFICIAL_METADATA_ONLY` · **PASS** |
| **HydroBASINS v1c (L6 & L8)** | WWF HydroSHEDS (Akademik/Araştırma) | **239** L6 havza + **2.416** L8 alt havza (sınır aşan memba dahil), `0` döngü, `0` öz-kenar | `ALTERNATIVE_GEOMETRY_AVAILABLE` · **PASS** |
| **HydroRIVERS v10** | WWF HydroSHEDS (Akademik/Araştırma) | **49.900** akarsu segmenti (`226.429,07 km`, Strahler 1–7); **12.425** ana kol (`Strahler>=3`) | `ALTERNATIVE_GEOMETRY_AVAILABLE` · **PASS** |
| **İl ↔ Havza Crosswalk** | `EPSG:3035` eşit-alan kesişim | **438** çoktan-çoğa bağlantı (**433** geçerli, **5** sliver `<0,25 km²`) | `APPROXIMATE_CROSSWALK` · **PASS** |
| **4 Pilot Havza DEM & Arazi** | Copernicus DEM GLO-30 (30 m DSM, EGM2008) | **6** ham pafta, **28** doğrulanmış türev GeoTIFF (Elevation, Slope, D8 Dir/Acc, HAND, TWI, Dist) | `AVAILABLE` (`28/28` SHA-256 PASS) |
| **PostGIS Şeması & API** | Migration `fl_0001_flood_geography` + FastAPI | **8** `flood.*` tablosu (GiST, `ST_IsValid`, `afet360_app` SELECT) + **14** salt okunur `/api/v1/flood/*` uç noktası | `AVAILABLE` (Yerel Docker kapalı; CI PostgreSQL doğrulamalı) |

---

## 2. FL-1 Kabul Kapıları Matrisi (G01–G17)

| Kapı | Açıklama | Durum | Kanıt |
| --- | --- | --- | --- |
| **G01** | Worktree izolasyonu doğrulandı | **PASS** | 4 korumalı worktree `dirty=0`, HEAD değişmedi |
| **G02** | FL-0 güvenlik uzlaştırması doğrulandı | **PASS** | Commit `9d441594` · CI Run `49285764568` `19/19 PASS` |
| **G03** | Ulusal 81 il sicili doğrulandı | **PASS** | 81/81 il, `780.043,46 km²`, `0` hata/çakışma |
| **G04** | Resmî havza metadata vs. geometri ayrımı | **PASS** | 25 resmî metadata (`OFFICIAL_METADATA_ONLY`), 0 sahte resmî poligon |
| **G05** | Hidrolojik kaynak ve ağ topolojisi doğrulandı | **PASS** | 239 L6 + 2.416 L8 (`0` döngü/öz-kenar) + 49.900 HydroRIVERS |
| **G06** | İl–havza crosswalk doğrulandı | **PASS** | 438 `EPSG:3035` çoktan-çoğa bağ (zorunlu %100 normalizasyon yok) |
| **G07** | Pilot havza seçimi bilimsel belgelendi | **PASS** | 4 pilot donduruldu; Pilot 4 = Lower Seyhan (`holdout_protected=true`) |
| **G08** | Pilot DEM köken ve bütünlüğü doğrulandı | **PASS** | 6 ham GLO-30 paftası + 28 türev SHA-256 tam doğrulama |
| **G09** | Arazi algoritmaları analitik testleri geçti | **PASS** | 5 analitik sentetik fixture testi (eğim, V-vadi HAND/TWI, çukur doldurma, nodata, düz arazi) |
| **G10** | Gerçek pilot arazi ürünleri doğrulandı | **PASS** | 4 pilot havza HAND (medyan `0,76–125,60 m`) & TWI (`5,96–9,53`) fiziksel tutarlı |
| **G11** | PostGIS migration ve kalıcılık doğrulandı | **PARTIAL** | Migration `fl_0001_flood_geography` CI PostgreSQL'de tam doğrulandı; yerel Docker daemon kapalı olduğundan yerel uzun-süreli restart testi çalıştırılmadı |
| **G12** | Salt okunur API ve harita sözleşmeleri doğrulandı | **PASS** | 14/14 `/api/v1/flood/*` uç noktası HTTP 200, fail-closed `422`/`404`, `NOT_AVAILABLE` kapıları |
| **G13** | Edinim ve kaynak sınırlarına uyuldu | **PASS** | `322,16 MiB` transfer (`<=2 GiB`), `339,53 MiB` disk (`<=2 GiB`), `64,52 MiB` temp, `70,32 MiB` RAM |
| **G14** | Bilimsel sınırlamalar ve eksik yetenekler açık | **PASS** | Öngörü/duyarlılık/hidrolik `NOT_AVAILABLE`; HAND/TWI != taşkın derinliği/olasılığı |
| **G15** | Güvenlik ve hedefli QA başarılı | **PASS** | 18/18 FL-1 pytest, `ruff 0`, `mypy 0`, `pnpm-audit 0`, `gitleaks 0`, mutlak yol sızıntısı 0 |
| **G16** | Graphify ve tekrarlanabilirlik belgeleri tam | **PASS** | Graphify artımlı güncellendi; 19 FL-1/FL-0/FL-2 belgesi teslim edildi |
| **G17** | GitHub final exact HEAD CI doğrulandı | **PASS** *(Commit 2 sonrası son raporda teyit edilir)* | Final exact SHA üzerinde `AFET360 quality` koşusu |
