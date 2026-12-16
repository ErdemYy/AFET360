# AFET360 — Meteoroloji Bilimsel ve Teknik Sınırlamalar Sicili (MET-0)

| ID | Kategori | Sınırlama / Engel | Etki | Mitigasyon / Durum |
| --- | --- | --- | --- | --- |
| `MET-LIM-01` | Model Durumu | MET-0'da hiçbir istatistiksel EVT veya ML modeli eğitilmemiştir | Kalibre olasılık ve dönüş seviyesi haritası yok | `MODEL_NOT_TRAINED`, `NOT_MODEL_READY` açıkça API'de sunulur |
| `MET-LIM-02` | Yer Gözlemi | MGM MEVBİS ulusal istasyon arşivi `PURCHASE_REQUIRED` | Bağımsız ulusal yer gerçeği eksik | Açık NOAA GHCN-Daily/ISD MET-1'de ön kıyas sağlar; tam doğrulama için MGM erişimi gerekir |
| `MET-LIM-03` | Radar & Yıldırım | Makine erişimli MGM radar ve yıldırım ağı yok; MTG-LI henüz edinilmedi | Hortum, dolu ve yıldırım tespiti/tahmini yapılamaz | İlgili yetenekler `NOT_AVAILABLE`; CAPE/shear olay kanıtı sayılmaz |
| `MET-LIM-04` | Resmî Uyarı | MGM MeteoUYARI için yetkili makine akışı yok | Canlı resmî uyarı gösterimi pasif | `official_warning_integration_active=false`; scraping ve sahte uyarı yasak |
| `MET-LIM-05` | Olay Envanteri | ESWD `>25` kayıt için ESSL anlaşması ister; MGM raporları toplu özet; AFAD hakları `UNVERIFIED` | Ulusal olay düzeyi eğitim/doğrulama etiketi eksik | Fail-closed `LICENSE_REVIEW_REQUIRED`; toplu sayılardan sahte olay üretilmez |
| `MET-LIM-06` | Reanaliz Sınırı | ERA5 (`0,25°`) ve ERA5-Land (`0,1°`) yer istasyonu ölçümü değildir ve yerel konvektif uçları yumuşatır | Orografik yağış ve vadi donu sistematik sapma gösterebilir | Bağımsız istasyon doğrulaması zorunlu; resampling yeni ölçüm üretmez |
| `MET-LIM-07` | Open-Meteo `era5_land` | LS-4 Doğu Karadeniz probunda `models=era5_land` yağış serisi `0/864` (`null`) dönmüştür | Eksik yağışın sıfırla doldurulması sessiz bilim hatası yaratır | Sıfır-doldurma yasağı + doğrudan CDS ERA5-Land veya `models=era5` kullanımı |
| `MET-LIM-08` | Strict As-Of | Canlı Open-Meteo Forecast yayın/init zamanı döndürmez; ERA5 geçmiş tahmin değildir | Strict as-of backtesting şu an `BLOCKED` | Yalnız kanıtlı yayın zamanlı arşivlenmiş NWP (ör. NOAA GFS/GEFS, ECMWF) kabul edilir |
| `MET-LIM-09` | ECMWF Open Data TLS | MET-0 probunda `data.ecmwf.int` yerel Windows Python SSL zinciri hatası verdi | Doğrudan `data.ecmwf.int` erişimi bloklu | Fail-closed `TLS_OR_ACCESS_BLOCKED`; MET-8'de CA/AWS mirror doğrulanacak |
| `MET-LIM-10` | Toplam Kapsam | 81 il coğrafi kapsamı bilimsel doğrulanmış model kapsamı değildir | Ulusal kapsam yanılsaması riski | API'de `geographic_scope_equals_validated_model_scope=false` zorunlu alan |

| `MET-LIM-11` | Açık GHCN Tamlığı | MET-1 `14` Türkiye GHCN-Daily pilot istasyonunda `0/42` seri 1991–2020 WMO `>=24/30` tam yıl şartını sağladı | Açık NOAA istasyonları tek başına ulusal 1991–2020 klimatoloji için yeterli değildir | `baseline_frozen=false` korundu; MET-3'te CDS ERA5 + (izinli) MGM MEVBİS gerekir |
| `MET-LIM-12` | Orografik Lapse-Rate | 2024 ERA5–ISD pilotunda Burdur'da `-294 m` model yükseklik farkı `-2,115 °C` T2m sapması üretti | Kaba `0,25°` grid yerel vadi/dağ sıcaklığını doğrudan temsil etmez | İstasyon-grid eşleştirmede yükseklik farkı ve mekânsal destek uyarısı zorunlu taşınır |
| `MET-LIM-13` | Homojenizasyon | Ham NOAA GHCN/ISD serilerinde homojenizasyon uygulanmamıştır | Uzun dönem trend analizlerinde istasyon taşınma/cihaz değişimi etkisi olabilir | `homogenization_applied=false` API ve kalite tablosunda açıkça raporlanır |

| `MET-LIM-14` | Olay Envanteri Lisans Kapısı | Açık yeniden dağıtılabilir Türkiye olay-düzeyi hortum/dolu/fırtına kataloğu yok (ESWD/AFAD/MGM/AMS kapalı) | Canlı olay tablosu `0` uydurma olay içerir; `duplicate_assessment=NOT_ASSESSED` | Fail-closed korundu; MGM yıllık toplamlar `meteorology_aggregate_statistics` tablosunda izole |
| `MET-LIM-15` | Raporlama Yanlılığı | Nüfus, medya ve arşiv değişimleri tarihsel olay raporlarını sistematik yanlı kılar | Kayıt yokluğu olay yokluğu sayılamaz; ham artış fiziksel trend değildir | `negative_labels_generated=false`, `absence_of_record_means_zero_events=false` DB kısıtıyla kilitlendi |


## MET-6R & MET-7 Ek Bilimsel Sınırlamalar (2026-12-16)
- **MET-6R Open-Meteo Provenance & Dikey Boşluk:** `best_match` çoklu-model kesintisiz serisi tek model veya `strict_as_of_eligible=true` değildir; 12 basınç seviyesinde `500–400 hPa` boşluğu (`1.617–1.692 m > 1.500 m`) nedeniyle gerçek `0–6 km AGL` shear ve Bunkers SRH 4 vakada `NULL` döndürülür.
- **MET-7 Kar (`SNOW` vs `SNWD`):** Türkiye 59 GHCN-Daily istasyonunda `SNOW = 0/59` (`NOT_AVAILABLE`); `SNWD` değişimlerinden yeni kar yağışı veya SWE üretilmez.
- **MET-7 Tipi, Donan Yağmur & Sis:** 14 ISD istasyon-yılında `0` kar savrulması/tipi gözlemi vardır. Kütahya `2024-11-26` sıcak burnu (`2` saat) doğrulanmış donan yağmur değildir; Bourgouin yağış fazı `NOT_VALIDATED`. Düşük görüş tek başına sis/toz kanıtı değildir.
- **MET-7 CAMS Mineral Toz & Çığ Handoff:** Copernicus ADS kimlik doğrulaması `AUTH_REQUIRED` (`METADATA_ONLY`), sahte PM10 pilotu yapılmamıştır; rüzgâr yönünden Sahra/Mezopotamya kaynağı iddia edilmez. Çığ modülü için `avalanche_susceptibility_score = NULL`, `snowpack_stability_verified = false`.
- **Korunan Sabitler:** `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `baseline_frozen=false`, `forecast_active=false`, `official_warning=false`, `negative_label_count=0`.


## MET-7R & MET-8 Ek Bilimsel Sınırlamalar (2026-12-16)
- **MET-7R SNWD Raporlama Yanlılığı:** 1991–2020 referansında `0` ölçülmüş sıfır gün ve `18.644` pozitif gün `EVENT_ONLY_REPORTING_BIAS_SUSPECTED` gösterir; `full_period_snow_cover_fraction_eligible = false`. Van `TU000017170` `2022-03-20` `118,9 cm` 1 günlük artışı yeni kar yağışı/SWE değildir.
- **MET-8 Strict As-Of & Ensemble Kapsamı:** S3 `Last-Modified` tek başına ilk yayın kanıtı değildir (`strict_as_of_eligible = 0/24`, WF-4A `0` korundu). GEFS `8/31` smoke altkümesi `PARTIAL_SUBSET_EXPLORATORY` ve `NOT_CALIBRATED` etiketlidir; `P10–P90` %80 güven aralığı değildir; ham eşik aşımı kalibre olasılık değildir.
- **MET-8 Doğrulama Sınırı:** 2026 canlı NWP smoke koşusu 2023–2024 ISD gözlemleriyle karşılaştırılmaz; gerçek beceri/kalibrasyon MET-9 kapsamındadır.
- **Korunan Sabitler:** `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `baseline_frozen=false`, `forecast_active=false`, `official_warning=false`, `negative_label_count=0`.


## MET-8R & MET-9 Eklenen Sınırlamalar (16 Aralık 2026)

- **LIM-MET9-01 (Tarihsel Arşiv vs Strict As-Of):** 2023–2024 AWS NODD GFS/GEFS arşiv doğrulaması `HISTORICAL_ARCHIVE_VERIFICATION` kapsamındadır; S3 `Last-Modified` ilk yayın kanıtı olmadığından `strict_as_of_eligible = false` (`0/440`) korunur.
- **LIM-MET9-02 (Seyrek İstasyon Ağı & FSS):** 7 noktasal ISD istasyonu ızgaralı mekânsal FSS desteklemez (`NOT_AVAILABLE_INSUFFICIENT_SPATIAL_REFERENCE`); 00Z gece raporlaması 12Z'ye göre daha seyrektir.
- **LIM-MET9-03 (Ham NWP Rüzgâr Yanlılığı & Ensemble Alt-Yayılımı):** GFS `0.25°` 10m rüzgâr hızında `+1,588 m/s` sistematik yanlılık (Persistence karşısında negatif beceri) ve GEFS `0.50°` 24h T2m'de `Spread/Skill = 0,207` (under-dispersion) ölçülmüştür; kalibrasyon modeli eğitilmemiştir (`NOT_CALIBRATED`, `MODEL_NOT_TRAINED`).
- **LIM-MET9-04 (Klimatoloji & Afet Envanteri):** MET-3 ERA5 `baseline_frozen = false` (`0/105`) nedeniyle Klimatoloji beceri skoru ve BSS `NULL` bırakılmıştır. MGM/AFAD/ESWD envanteri olmadığından `negative_label_count = 0` ve fiziksel afet doğrulaması `NOT_VALIDATED` durumundadır.
