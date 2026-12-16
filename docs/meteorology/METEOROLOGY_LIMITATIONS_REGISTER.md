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
