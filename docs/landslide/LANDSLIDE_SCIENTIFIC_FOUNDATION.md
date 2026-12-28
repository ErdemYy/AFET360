# AFET360 — Türkiye Ulusal Heyelan Araştırma Modülü Bilimsel Temeli (LS-0)

**Sürüm:** `landslide-ls0.v1` · **Tarih:** 15 Aralık 2026 · **Durum:** `REVIEW_REQUIRED` (LS-0 Temel Aşaması)  
**Ana Faz İlişkisi:** Phase 8 — Landslide & Weather Intelligence

## 1. Kapsam ve Platform Konumu

Heyelan Araştırma Modülü, bağımsız bir ürün değil; mevcut AFET360 çoklu afet platformunun FastAPI modüler monolit mimarisi, ortak bilimsel veri sözleşmeleri (`apps/api/afet360_api/science/common.py`) ve PostgreSQL/PostGIS altyapısı üzerine inşa edilen yeni bilimsel araştırma modülüdür.

- **Ulusal coğrafi tasarım kapsamı:** Türkiye'nin **81 ili** (~783.562 km²).
- **Ulusal doğrulanmış model kapsamı (LS-0):** **`NONE_LS0_FOUNDATION_ONLY`** — Ulusal coğrafi tasarım kapsamı ile ulusal ölçekte doğrulanmış model kapsamı kesin olarak ayrılır. LS-0'da model eğitimi, toplu veri indirimi, gerçek tehlike tahmini veya resmî uyarı üretimi yapılmaz.
- **Mevcut platform koruması:** `main` (`01c7b99`) üzerindeki Phase 0–3, Muğla terrain altyapısı (`0010_terrain_raster_foundation`) ve diğer geliştirme dalları (PR #6–#13) değiştirilmez.

## 2. Zorunlu Bilimsel Kavram Ayrımı

AFET360 Heyelan modülü aşağıdaki 12 kavramı veri sözleşmelerinde (`LandslideConceptClass`) ve tüm API/belge çıktılarında kesin olarak ayırır:

| Kavram | Bilimsel Tanım | Yasaklı Karıştırma |
| --- | --- | --- |
| `HISTORICAL_LANDSLIDE_OBSERVATION` | Kanıtlanmış zaman bilgisine (`EXACT_TIMESTAMP`..`DECADE_OR_PERIOD`) sahip tarihsel heyelan gözlemi | Tarihsiz envanter poligonuyla birleştirilemez |
| `LANDSLIDE_INVENTORY_GEOMETRY` | Zaman bilgisi olmayan jeomorfolojik/arazi envanter poligonu (örn. MTA pafta poligonları) | Uydurma `occurrence_date` atanamaz |
| `LANDSLIDE_SUSCEPTIBILITY` | Mekânsal şartlandırıcı faktörlere bağlı göreli duyarlılık ("nerede?" sorusu) | **Zamansal heyelan olasılığı veya risk değildir** |
| `TEMPORAL_HAZARD` | Belirli büyüklükte heyelanın belirli zaman penceresinde gerçekleşme olasılığı ("nerede, ne zaman, ne büyüklükte?") | Statik duyarlılıkla eşdeğer değildir |
| `EXPOSURE` | Tehlike veya duyarlılık alanındaki nüfus, yol, kritik altyapı ve yerleşim varlıkları | Hasar veya risk hükmü değildir |
| `VULNERABILITY` | Maruz kalan unsurların fiziksel/yapısal hasar görebilirlik fonksiyonu | Mühendislik parsel sertifikası değildir |
| `RISK` | Tehlike × Maruziyet × Hasar Görebilirlik birleşimi | Eğim haritası veya duyarlılık haritası risk değildir |
| `GROUND_DEFORMATION` | Uydu InSAR (Sentinel-1 PSI/SBAS) veya GNSS ile ölçülen yüzey hareketi | **Tek başına doğrulanmış heyelan değildir** |
| `TRIGGERING_CONDITION` | Yağış yoğunluk-süre (I-D), öncül yağış, kar erimesi veya sismik sarsıntı eşiği | Eşik aşımı kesin heyelan garantisi değildir |
| `HYPOTHETICAL_SCENARIO` | Varsayılan yağış/deprem girdisi altında koşullu senaryo | Gerçekleşmiş gözlem veya kesin tahmin değildir |
| `RESEARCH_FORECAST` | Kalibre edilmiş, ön-kayıtlı deneysel araştırma öngörüsü (`LS-0`'da **`DISABLED`**) | Resmî uyarı yerine geçmez |
| `OFFICIAL_WARNING` | Yalnız yetkili kamu kurumlarınca (AFAD, MGM) yayımlanan resmî uyarı (`DISABLED`) | AFET360 tarafından asla üretilmez |

### Değişmez Bilimsel Sınırlar

1. **Duyarlılık haritası zamansal heyelan olasılığı değildir.**
2. **Eğim haritası heyelan risk haritası değildir.**
3. **InSAR deformasyonu tek başına doğrulanmış heyelan değildir.**
4. **Yağış eşiğinin aşılması kesin heyelan oluşacağı anlamına gelmez.**
5. **Deprem sonrası mekânsal yakınlık tek başına nedensellik kanıtı değildir.**
6. **Eksik veri veya envanter boşluğu asla sıfır olay ya da doğrulanmış negatif etiket değildir.**
7. **Bina veya parsel ölçeğinde mühendislik güvenliği iddiası üretilmez.**

## 3. Ulusal Coğrafya, CRS ve Arazi Tasarımı

### 3.1 Koordinat Referans Sistemi (CRS) Stratejisi

- **Saklama ve değişim CRS'si:** `EPSG:4326` (WGS84, RFC 7946 GeoJSON uyumlu).
- **Ulusal alan/yoğunluk analizi adayı:** `EPSG:3035` (ETRS89-LAEA) veya Türkiye Lambert Eşit Alan projeksiyonu.
- **Bölgesel metrik arazi/eğim türetimi:** Bölgeye özgü UTM zonları (`EPSG:32635` Batı, `EPSG:32636` Orta, `EPSG:32637` Doğu, `EPSG:32638` En Doğu) veya TUREF TM zonları (`EPSG:5253–5259`).
- **Muğla `EPSG:32635` sınırı:** Phase 3A/3C'de Muğla pilotu için kullanılan tek zonlu `EPSG:32635`, Türkiye'nin doğusunda yüksek ölçek/açı bozulması üreteceğinden **tüm Türkiye'ye uygulanmaz**.
- **Muğla 10 km / 5 km grid sınırı:** Orman yangını için tasarlanan 10 km ve 5 km grid'ler yamaç eğimini ve vadi rölyefini aşırı düzleştirdiğinden **heyelan duyarlılık modellemesi için uygun değildir**; yalnızca çapraz afet (cross-hazard) özetlemesinde kullanılabilir.

### 3.2 Mekânsal Birim Karşılaştırması

| Mekânsal Birim | Önerilen Rol | Bilimsel Güçlü Yön | Bilimsel Sınırlama | Ulusal Birim Tahmini |
| --- | --- | --- | --- | --- |
| **30 m Düzenli Raster** | Temel arazi türevleri & piksel benchmark | Copernicus DEM GLO-30 (~30 m) ile birebir hizalanır | Aynı poligondan komşu pikseller rastgele bölünürse ağır mekânsal sızıntı; ~8,7×10⁸ hücre | ~870 milyon piksel |
| **90 m Düzenli Raster** | Ulusal ön tarama & CPU-bütçeli keşif | 30 m'ye göre 9× düşük bellek/disk | Dik vadileri, yol şevlerini ve sığ heyelan taçlarını düzleştirir | ~97 milyon piksel |
| **Yamaç Birimleri (Slope Units)** | **LS-5 birincil önerilen modelleme birimi** (Alvioli et al., 2016) | Jeomorfolojik su bölümü–drenaj yamaç bütünlüğü; piksel otokorelasyonunu azaltır | DEM artefaktlarına ve `r.slopeunits` parametrelerine duyarlı | ~3×10⁵ – 1,5×10⁶ birim |
| **Havzalar (Catchments / HydroBASINS)** | Hidrolojik özetleme, yağış eşiği ve Sel modülü köprüsü | SYGM 25 havza ve nehir tıkanması araştırmasıyla uyumlu | Havza içi yamaç duyarlılığı için fazla kaba | 25 ana havza / ~2.500–10.000 alt havza |
| **İdari Birimler (İl / İlçe)** | İRAP uyumu ve özet raporlama | 81 il / 973 ilçe kamu yönetişimine uygun | Jeomorfolojik anlamı yoktur; **model birimi olamaz** | 81 il / 973 ilçe |
| **Olay Poligonları (Event Footprints)** | Kanonik tarihsel envanter & alan-frekans analizi | Gerçek kayma geometrisi ve akma mesafesini korur | Nokta kataloglarında (COOLR, medya) mevcut değildir | Lisanslı envantere bağlı |

### 3.3 DSM vs. DTM Ayrımı ve Aday Arazi Özellikleri

Copernicus DEM GLO-30 (~30 m) bir **Digital Surface Model (DSM)** ürünüdür; bitki örtüsü kanopisini ve yapıları içerir, çıplak arazi DTM'si değildir. Aday 12 arazi özelliği: `elevation_m`, `slope_deg`, `aspect_deg_circular` (dairesel sin/cos), `plan_curvature`, `profile_curvature`, `twi`, `spi`, `tri`, `tpi`, `relative_relief`, `drainage_distance_m`, `drainage_density`.

**Ulusal DEM & Türev Depolama Tahmini (Türkiye ~783.562 km², ~110 adet 1°×1° pafta):**
- Ham Copernicus DEM GLO-30 COG: **~3,0 – 4,5 GiB**
- 30 m türetilmiş float32 COG seti (eğim, bakı, eğrilikler, TWI, SPI, TRI, TPI, drenaj — 10–12 katman, ZSTD/DEFLATE sıkıştırmalı): **~25 – 45 GiB** (ulusal) · **~0,8 – 2,5 GiB** (pilot bölge başına)
- 90 m ulusal tarama seti: **~3 – 5 GiB**
- Yamaç birimi öznitelik önbelleği (GeoParquet): **~0,2 – 1,0 GiB**

## 4. Aday Pilot Bölgeler ve Coğrafi Holdout Önerisi

Tüm pilot seçimleri, ölçek ve çözünürlük kararları **`CANDIDATE_PENDING_USER_APPROVAL`** durumundadır; kullanıcı onayı olmadan dondurulmaz.

| Aday Pilot Bölge | Temsili İller | Envanter (1–5) | Jeoloji (1–5) | Yağış (1–5) | Deprem (1–5) | Veri Kal. (1–5) | Bağımsız Doğr. (1–5) | Ağırlıklı Puan | Önerilen Rol |
| --- | --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | --- |
| **Doğu Anadolu / DAFZ** | Kahramanmaraş, Malatya, Adıyaman, Hatay, Elazığ | 5 | 5 | 3 | 5 | 4 | 5 | **4,55** | Eş-sismik özel pilot adayı (Görüm et al. 2023/2026) |
| **Doğu Karadeniz** | Rize, Trabzon, Artvin, Giresun, Ordu | 5 | 4 | 5 | 2 | 4 | 5 | **4,45** | Birincil yağış-tetiklemeli pilot adayı (Çömert et al. 2025) |
| **Marmara** | İstanbul, Kocaeli, Sakarya, Bursa, Yalova | 4 | 4 | 3 | 5 | 4 | 4 | **4,00** | İkincil kentsel/sismik pilot adayı (Duman et al., İBB) |
| **Batı Karadeniz** | Bartın, Kastamonu, Zonguldak, Sinop, Karabük | 3 | 4 | 4 | 3 | 4 | 5 | **3,85** | **Bağımsız coğrafi holdout adayı** (Doğu Karadeniz transfer testi) |
| **Muğla ve Ege** | Muğla, İzmir, Aydın, Manisa | 2 | 3 | 3 | 4 | 5 | 3 | **3,20** | Çapraz afet sinerji adayı (Phase 3C/4A yangın sonrası yamaç) |
| **Akdeniz (Toros)** | Antalya, Mersin, Adana, Isparta | 2 | 4 | 3 | 3 | 3 | 3 | **2,95** | İkincil karstik/kaya düşmesi adayı |

## 5. Çapraz Afet (Cross-Hazard) Mimarisi

Gelecekte Phase 9 Cascading Hazard Intelligence ile uyumlu olacak şekilde 6 ilişki sürümlü `CrossHazardRelationContract` sözleşmesiyle tanımlanmıştır (`causal_claim_allowed=False`):
1. `eq-to-landslide`: Deprem → eş-sismik heyelan (`EMPIRICAL_CO_OCCURRENCE`)
2. `rainfall-to-landslide`: Yağış → yağış tetiklemeli heyelan (`EMPIRICAL_CO_OCCURRENCE`)
3. `wildfire-to-postfire-landslide`: Orman yangını → bitki örtüsü kaybı → yangın sonrası yamaç duraysızlığı (`HYPOTHESIS_ONLY`)
4. `landslide-to-river-blockage-flood`: Heyelan → vadi/nehir tıkanması → olası taşkın (`HYPOTHESIS_ONLY`)
5. `coastal-landslide-to-tsunami`: Kıyı heyelanı → olası tsunami (`HYPOTHESIS_ONLY`)
6. `snowmelt-to-landslide`: Kar erimesi → yamaç duraysızlığı (`HYPOTHESIS_ONLY`)

LS-0'da mevcut orman yangını, deprem ve sel modüllerinde hiçbir değişiklik yapılmaz; gelecekteki entegrasyon sürümlü adapter sınırları üzerinden planlanır.
