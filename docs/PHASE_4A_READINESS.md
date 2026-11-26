# AFET360 — Phase 4A Başlangıç Hazırlık Raporu (Orman Yangını Araştırması)

- **Durum:** `REVIEW_REQUIRED` (Phase 4A / 4A-R / 4A-R2 / 4A-R3 çok yıllı kontrollü veri edinimi ve üretim hazırlığı tamamlandı; model eğitimi, FWI hesabı, negatif etiket üretimi ve Phase 4B başlatılmamıştır — bkz. [Phase 4A-R3 Raporu](reports/PHASE_4A_R3_REPORT.md) · [Çok Yıllı Edinim Planı](WILDFIRE_MULTIYEAR_ACQUISITION_PLAN.md) · [Phase 4A Raporu](reports/PHASE_4A_REPORT.md))
- **Aktif Geliştirme Ajanı:** Google Antigravity
- **Referanslar:** [ROADMAP.md](ROADMAP.md) · [SCIENTIFIC_BOUNDARIES.md](SCIENTIFIC_BOUNDARIES.md) · [TEMPORAL_SEMANTICS.md](TEMPORAL_SEMANTICS.md) · [SCIENTIFIC_DATA_READINESS.md](SCIENTIFIC_DATA_READINESS.md) · [research/README.md](research/README.md)

## 1. Bilimsel Problem, Hedef Değişken ve Ufuklar

| Başlık | Mevcut Protokol ve Phase 4A Sınırı |
| --- | --- |
| **Kesin hedef değişken** | Doğrulanmış yangın tutuşması değil, Muğla 10 km primary (ve 5 km duyarlılık) grid hücrelerinde belirli tahmin ufku içinde **yeni uydu termal anomali kümesi (VIIRS active fire detection cluster)** oluşumu. Termal tespit ile yer doğrulamalı yangın başlangıcı ayrımı korunur. |
| **Tahmin ufukları** | Onaylı araştırma ufukları: **24 saat, 48 saat ve 72 saat**. Her ufuk ayrı değerlendirilir; veri yetersizliği durumunda ufuk bazında `INSUFFICIENT_DATA` raporlanır. |
| **Gerekli tarihsel dönem** | Mevcut tekil pilot kesiti model eğitimi için yetersizdir. Phase 4A'da Muğla için çok yıllı (en az 2018–2025 arası çoklu yangın sezonu; eğitim, ayrı kalibrasyon ve tutulmuş test sezonlarını destekleyecek) tarihsel dönem kapsamı tasarlanacaktır. |
| **Mevcut 138 VIIRS gözleminin sınırlamaları** | Mevcut 138 NOAA-20 VIIRS Standard tespiti yalnızca tek bir tarihsel pilot penceresine aittir, tekil olay kümelenmesi gösterir ve eğitim/kalibrasyon/test ayrımı için istatistiksel olarak yetersizdir. |

## 2. Veri Kaynakları, Arşiv ve Gözlem Kapsamı

| Başlık | Phase 4A Araştırma ve Edinim Seçenekleri |
| --- | --- |
| **Tarihsel FIRMS veri edinimi** | NASA FIRMS Standard Archive (VIIRS NOAA-20 / SNPP / NOAA-21) ücretsiz CSV/JSON arşiv indirme veya sınırlı Area API (MAP_KEY mevcut, kota dostu toplu arşiv tercih edilir). |
| **Gerçek meteorolojik arşiv kaynakları** | (a) **ERA5 / ERA5-Land** (Copernicus CDS veya Open-Meteo Historical Weather API — reanalysis), (b) **Open-Meteo Historical Forecast / Previous Runs API** (tarihsel NWP tahmin koşuları; 30 Kasım 2026 ICON native grid değişikliği izlenecektir). |
| **Tarihsel tahmin vs. reanalysis ayrımı** | Reanalysis (ERA5) geçmişte gerçekleşmiş atmosfer durumunu temsil eder; operasyonel tahmin (NWP) yerine geçmez. `as-of` tahmin deneyleri (H5) yalnızca gerçek yayın/başlatma kanıtı bulunan tarihsel tahmin koşularıyla yapılır; reanalysis yalnızca fiziksel taban/FWI duyarlılığı için ayrı etiketlenir. |
| **Observation coverage & cloud mask** | FIRMS tespit listesi tek başına yokluk kanıtı değildir. Gerçek gözlem kapsamı için NASA LAADS DAAC / Earthdata üzerinden VIIRS swath geometrisi ve bulut maskesi (ör. `VNP03IMG` / `VNP35_L2` / `VJ135_L2` veya EFFIS yanmış alan çapraz kontrolü) Phase 4A'da fizibilite olarak incelenecektir. |
| **Pozitif, negatif ve UNKNOWN etiket politikası** | **Pozitif:** Doğrulanmış çoklu/tekil VIIRS termal kümesi. **Negatif:** Yalnızca bulut/swath gözlem fırsatı kanıtlanmış ve tespit bulunmayan hücre-zaman dilimleri. **UNKNOWN:** Gözlem kapsamı kanıtlanamayan tüm hücreler (sessizce negatif `0` yapılmaz). |
| **Bitki örtüsü ve arazi örtüsü** | ESA WorldCover (10 m, CC BY 4.0) veya CORINE Land Cover (CLMS) + isteğe bağlı MODIS/VIIRS NDVI/EVI (Earthdata); yakıt/örtü sınıfları Muğla 10 km / 5 km gridine özetlenecektir. |
| **Topografik feature'ların uygunluğu** | Phase 3C'de üretilen 1.042 hücrelik yükseklik, Horn eğim ve dairesel bakı (`sin`/`cos`, `R`, `reliable_direction`) özellikleri statik fiziksel ortak değişkenler olarak doğrudan kullanılabilir; DSM (2011–2015) ve EGM2008 sınırları model kartında belirtilir. |

## 3. Bilimsel Bütünlük, Sızıntı ve Kaynak Bütçesi

- **Historical `as-of` ve `publication_evidence`:** `retrieved_at` asla `forecast_initialized_at` veya `published_at` yerine kullanılmaz; yayın zamanı kanıtı olmayan kayıtlar `as_of_eligible=false` kalır.
- **Spatial ve temporal data leakage riskleri:** Aynı çok günlük yangın olayının hem eğitim hem test kümesine düşmesi (olay grubu + zaman tamponu / purge gerekir), reanalysis verisinin gerçek zamanlı tahmin gibi kullanılması, rastgele k-fold bölme (bunun yerine blok zaman/sezon split zorunlu) ve normalizasyonun tüm veri üzerinde yapılması engellenir.
- **Veri hacmi ve donanım gereksinimleri:** Muğla pilotu (229 × 10 km / 813 × 5 km hücre × 5–7 yıllık günlük/saatlik seri) CPU öncelikli yerel ortamda (~15 GiB RAM, 20 GiB pilot disk sınırı içinde) Parquet/PostGIS özet tablolarıyla yönetilebilir; ham uydu swath/bulut arşivi indirilecekse disk bütçesi Phase 4A başında kilitlenir.
- **Hesap / credential ve ücretsiz seçenekler:**
  - *Anahtarsız / açık:* Open-Meteo Archive (akademik/ticari olmayan), ESA WorldCover, Copernicus DEM (mevcut), EFFIS kamu ürünleri.
  - *Ücretsiz hesap / token gerektiren:* NASA FIRMS `MAP_KEY` (yerel `.env` mevcut), NASA Earthdata Login (VIIRS swath/cloud/NDVI için ücretsiz), Copernicus CDS API (doğrudan ERA5-Land NetCDF için ücretsiz).
- **Model eğitimi öncesi bilimsel kabul kriterleri (Phase 4A → 4B/4C kapısı):**
  1. Kilitli çok yıllı Muğla olay/tespit envanteri ve bağımsız sezon sayısı doğrulaması.
  2. `UNKNOWN` vs. doğrulanmış negatif etiket ayrımının şema ve veri düzeyinde kanıtlanması.
  3. Reanalysis ve tarihsel tahmin kaynaklarının `as_of_eligible` bayraklarıyla ayrılması.
  4. Sıfır veri sızıntısı (temporal purge + olay gruplaması) kilitli bölme manifesti.
  5. Tüm kaynakların lisans, atıf ve SHA-256 provenance kayıtlarının tamamlanması.

> **Kapsam sınırı:** Bu belge yalnızca Phase 4A başlangıç hazırlığıdır. Model seçimi, FWI hesabı, negatif etiket üretimi, feature matrix ve model eğitimi kullanıcı tarafından Phase 4A / 4B açıkça onaylanmadan başlatılmaz.
