# Kontrollü tarihsel edinim

Üç kayıtlı plan, yerel tek seferlik leased iş üzerinden çalışır. Kullanıcı API üzerinden dış istek başlatamaz. Plan kimliği tarih, ürün, konum ve bütçeyi belirler. Tek istek ve tek deneme kullanılır. FIRMS en çok 2 MiB, meteoroloji en çok 16 KiB/istek. Tarihsel planlar scheduler iş tipleri arasında yer almaz.

| Plan | Ürün | Kapsam |
| --- | --- | --- |
| `firms-marmaris-standard` | NOAA-20 VIIRS Standard `VIIRS_NOAA20_SP` | 22 Haziran 2022 UTC ve Muğla pilot istek bbox. Gün seçimi OGM'nin belgelediği 21 Haziran Marmaris yangını dönemidir. |
| `mugla-historical-forecast` | Open-Meteo Historical Forecast `icon_global` | 22 Haziran 2025 UTC, Muğla merkez pilot noktası, `temperature_2m` ve `precipitation`. |
| `mugla-era5-reanalysis` | Open-Meteo Historical Weather `era5` | Aynı gün, nokta ve değişkenler, ayrı köken ve ürün revizyonu. |

FIRMS Standard ve NRT için aynı parse semantiği, ayrı ürün ve ayrı kayıt kimliği uygulanır. NOAA-20/21 NRT güncel adaylardır. Suomi-NPP 2 Kasım 2026 sonrası yeni gözlem almaz. NRT'nin dönen kısa arşiv penceresi ürün bazında kontrol edilir. Standard veri daha sonra işlenir. Her gün penceresi ve bbox bir istek kapsamıdır. FIRMS tespitleri, alanın swath ve bulut kapsamını belirleyemez. [NASA Area API](https://firms.modaps.eosdis.nasa.gov/api/area/) · [NASA Data Availability](https://firms.modaps.eosdis.nasa.gov/api/data_availability/) · [OGM olay kaydı](https://www.ogm.gov.tr/tr/haberler/marmaris-orman-yangiyla-mucadelemiz-tum-hiziyla-devam-ediyor)

Historical Forecast ardışık koşuların ilk saatlerinden derlenen seridir. Previous Runs sabit lead-time, Single Runs ise UTC başlangıcı seçilen ayrı koşudur. Tarihsel Weather ERA5 reanalizidir. Sağlayıcının geçmişte ne zaman yayınladığı kanıtlanmadan hiçbir ürün strict as-of girdisi olmaz. İlk iki hava ürünü ayrı SourceDataset ve SourceRevision taşır. Sıcaklık anlık, yağış saat etiketiyle biten önceki saat toplamıdır. Diğer iki arşiv ürününe bu pilotta istek yapılmadı. [Historical Forecast](https://open-meteo.com/en/docs/historical-forecast-api) · [Previous Runs](https://open-meteo.com/en/docs/previous-runs-api) · [Single Runs](https://open-meteo.com/en/docs/single-runs-api) · [Historical Weather](https://open-meteo.com/en/docs/historical-weather-api)

Arşiv ham gövdeleri izinli yerel DB'de rol sınırlı saklanır. API güvenli tarihsel manifesti sunar. Meteoroloji tarihsel örnekleri canlı forecast tablolarını artırmaz. [Manifest](DATASET_MANIFEST_SPEC.md) · [Edinim kanıtı](reports/PHASE_2E_REPORT.md)
