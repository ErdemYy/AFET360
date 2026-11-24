# Meteorolojik veri modeli

Bilimsel depolama `SourceRevision`, `ProvenanceRecord`, mevcut `science.forecast_runs` ve `science.weather_forecasts` tablolarını kullanır. Canlı snapshot alındığında ayrı bir edinim makbuzu iş kimliğini, istek URL ve imzasını, HTTP durumunu ve boyutunu, SHA-256'yı, parser ve dokümantasyon sürümünü, edinim saatini, istenen ve dönen WGS84 noktayı, kayıt ve eksik değer sayılarını bağlar. `source_revision_sha256` ilk kayıttaki ham gövdeyi, `response_sha256` seçilen edinimi gösterir. [Şema](DATABASE_SCHEMA.md)

`model` istekteki `icon_global` değerini saklar. `reported_model`, `forecast_initialized_at`, `forecast_issued_at`, `published_at` ve `available_at` canlı üründe `null`. Erişim kanıtı `UNKNOWN`, belirsizlik `UNKNOWN`, as-of uygunluğu `false`. `retrieved_at` AFET360'ın yanıtı aldığı UTC gözlemidir. `generationtime_ms` sağlayıcının işlem süresidir. Snapshot kimliği AFET360 tarafından verilir. Aynı meteorolojik geçerlilik saati farklı içerikli snapshot'larda ayrı kalır. Kaynak modelin koşu veya düzeltme kimliği bilinmediği için her benzersiz içerik ayrı kaynak nesnesi ve revizyon 1 olur.

## Saatlik değişken kataloğu

Canonical ve provider adı aşağıda aynıdır. Kod, toprak katmanlarının her birini ayrı değişken olarak yayımlar. Aşağıdaki sınırlar sözdizimi/fizik veri kapısıdır. Sıcaklık için alt sınır mutlak sıfırdır. Model çeşitleri arasında katman veya değer eşdeğerliği varsayılmaz. API `/api/v1/weather/variables` aynı kataloğu sunar. [Forecast değişkenleri](https://open-meteo.com/en/docs) · [DWD değişkenleri](https://open-meteo.com/en/docs/dwd-api)

| Canonical / provider adı | Kaynak → normalize birimi | Kabul aralığı | Zaman | Kullanım amacı | ICON Global |
| --- | --- | --- | --- | --- | --- |
| `temperature_2m` | °C → °C | ≥ −273,15 | Anlık | 2 m hava sıcaklığı | Pilot doğrulandı |
| `relative_humidity_2m` | % → % | 0–100 | Anlık | 2 m bağıl nem | Pilot doğrulandı |
| `precipitation` | mm → mm | ≥ 0 | Önceki saat toplamı | Toplam yağış su eşdeğeri | Pilot doğrulandı |
| `wind_speed_10m` | km/h → m/s | ≥ 0 | Anlık | Yüzey rüzgârı | Pilot doğrulandı |
| `wind_direction_10m` | ° → ° | 0–360 | Anlık | Rüzgârın geldiği yön | Pilot doğrulandı |
| `wind_gusts_10m` | km/h → m/s | ≥ 0 | Önceki saat maksimumu | Rüzgâr hamlesi | Pilot doğrulandı |
| `dew_point_2m` | °C → °C | ≥ −273,15 | Anlık | Nem tanılaması | DWD kataloğu |
| `vapour_pressure_deficit` | kPa → kPa | ≥ 0 | Anlık | Atmosferik kuruma koşulları | DWD kataloğu |
| `soil_moisture_{0_to_1,1_to_3,3_to_9,9_to_27,27_to_81}cm` | m³/m³ → m³/m³ | 0–1 | Anlık | Katmana özgü hacimsel su | DWD kataloğu |
| `soil_temperature_{0,6,18,54}cm` | °C → °C | ≥ −273,15 | Anlık | Katmana özgü ısıl durum | DWD kataloğu |
| `cloud_cover` | % → % | 0–100 | Anlık | Toplam bulut alan oranı | DWD kataloğu |
| `shortwave_radiation` | W/m² → W/m² | ≥ 0 | Önceki saat ortalaması | Yüzey enerji girdisi | DWD kataloğu |
| `evapotranspiration` | mm → mm | ≥ 0 | Önceki saat toplamı | Model su dengesi | DWD ailesi belgeli, Global alt modeli teyit bekliyor |
| `et0_fao_evapotranspiration` | mm → mm | ≥ 0 | Önceki saat toplamı | Referans su talebi, API türetimi | DWD kataloğu |

Birincil altı seri toplanır. İkincil değişkenlerin canlı kapsamı doğrulanmadı. `null` için yerine değer konmaz. Kabul edilen eksik değer saatlik satır üretmez, ancak makbuzun eksik sayısına ve ilgili ufkun eksik saatlerine girer. Sıfır geçerli fiziksel veriyse aynen kalır. Rüzgâr hızı ve hamlesi `km/h ÷ 3.6` ile m/s olur.

`valid_at` sağlayıcının saat etiketidir. Anlık giriş satırının depolama aralığı `[t,t+1h)`, birikim ve maksimumun desteği `[t−1h,t)`. Saatlik uç noktanın tarih filtresi `valid_at` üzerinden çalışır. `quality=VALID` girdi kontrollerini geçen sayısal değerleri ifade eder. `quality=PARTIAL`, null veya kısa snapshot tespitidir. Zamanla daralan kapsama ayrı gösterilir. Yapısal hata veya fiziksel sınır ihlali, bütün yanıtı reddeder ve görevde `VALIDATION_ERROR` bırakır. Geriye doğru interpolasyon kullanılmaz.

Aynı konum/sorgu, parser sürümü ve içerik aynı snapshot'a bağlanır. İçerik parmak izi JSON sıralamasından ve `generationtime_ms` alanından bağımsızdır. Yeni edinim ayrı makbuz taşır. İçerik değişirse yeni snapshot, kaynak revizyonu ve provenance oluşturulur. Worker tamamlaması, makbuz ve bilimsel satırlar tek PostgreSQL transaction'ında yazılır. Aynı anlık görüntüyü yazacak worker'lar kısa transaction kilidinde sıralanır. Kaybedilmiş lease veya iptal işlemi yayın yapmaz. [Kuyruk tasarımı](JOB_QUEUE_DESIGN.md)
