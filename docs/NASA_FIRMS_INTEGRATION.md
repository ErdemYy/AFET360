# NASA FIRMS canlı uydu gözlem entegrasyonu

Phase 2C, Muğla pilot istek kutusu üzerinde NASA LANCE FIRMS (EOSDIS) VIIRS 375 m termal anomali / aktif yangın gözlemlerini güvenli ve bilimsel olarak izlenebilir biçimde AFET360'a entegre eder. Çıktı türü `OBSERVED` uydu termal tespitidir; doğrulanmış yangın başlangıcı, tutuşma noktası, yanık alan veya resmî afet uyarısı değildir. [Bilimsel sınırlar](SCIENTIFIC_BOUNDARIES.md)

## Resmî kaynak ve kota doğrulaması (24 Kasım 2026)

- **Area API:** `https://firms.modaps.eosdis.nasa.gov/api/area/csv/{MAP_KEY}/{SOURCE}/{west,south,east,north}/{day_range}[/{YYYY-MM-DD}]` (`day_range` 1–5 gün).
- **Data Availability API:** `https://firms.modaps.eosdis.nasa.gov/api/data_availability/csv/{MAP_KEY}/ALL` — canlı başlık şeması `data_id,min_date,max_date` (12 ürün satırı, `text/plain;charset=UTF-8`).
- **MAP_KEY durum ve kota:** `https://firms.modaps.eosdis.nasa.gov/mapserver/mapkey_status/` — doğrulanan limit **5.000 transaction / 10 dakika**. HTTP istek sayısı transaction maliyetiyle eşit değildir (tek `data_availability/ALL` çağrısı 5 transaction tüketir; 3 adet 1 günlük Muğla Area CSV isteği toplam 4 transaction tüketmiştir).
- **Lisans ve atıf:** NASA EOSDIS açık veri politikası (`https://science.nasa.gov/researchers/science-information-policy/`). Atıf: *Active fire / thermal anomaly data by NASA LANCE FIRMS (EOSDIS), VIIRS 375m. Normalized by AFET360.*

## VIIRS kaynak kataloğu

| Product ID | Uydu / Sensör | Aile | Nominal çözünürlük | Canlı arşiv aralığı (24.11.2026) | Not |
| --- | --- | --- | --- | --- | --- |
| `VIIRS_SNPP_NRT` | Suomi-NPP / VIIRS | NRT | 375 m | `2026-09-01` – `2026-11-02` | Tarihsel kart. NASA yeni gözlem teslimini 2 Kasım 2026'da sonlandırdı. |
| `VIIRS_SNPP_SP` | Suomi-NPP / VIIRS | STANDARD | 375 m | `2012-01-20` – `2026-08-31` | Standart bilimsel arşiv (`type` sütunu içerir) |
| `VIIRS_NOAA20_NRT` | NOAA-20 / VIIRS | NRT | 375 m | `2026-09-01` – `2026-11-24` | Pilot NRT (~3 saat küresel gecikme) |
| `VIIRS_NOAA20_SP` | NOAA-20 / VIIRS | STANDARD | 375 m | `2018-04-01` – `2026-08-31` | Standart bilimsel arşiv |
| `VIIRS_NOAA21_NRT` | NOAA-21 / VIIRS | NRT | 375 m | `2024-01-17` – `2026-11-24` | Pilot NRT (~3 saat küresel gecikme) |
| `VIIRS_NOAA21_SP` | NOAA-21 / VIIRS | STANDARD | 375 m | `2023-03-01` – `2026-08-31` | Standart bilimsel arşiv |

NRT ve Standard ürünler ayrı `science.source_datasets` kayıtları olarak tutulur ve birbirine karıştırılmaz. MODIS ve diğer sensörler gelecekteki genişleme için belgelenmiştir; Phase 2C kapsamı dışındadır. Nominal 375 m piksel boyutu nadir merkezinde geçerlidir; tarama kenarlarında büyür (`scan`, `track` km) ve kesin tutuşma konumu ya da yanan alan ölçüsü değildir.

Güncel NRT pilot adayları NOAA-20 ve NOAA-21'dir. Suomi-NPP eski makbuzlar ve tarihsel inceleme için altı kartlık katalogda kalır. [NASA FIRMS duyurusu](https://firms.modaps.eosdis.nasa.gov/content/notifications/firms/news.html)

## Muğla pilot istek kutusu (`mugla-pilot-bbox`)

- **Koordinat sırası:** `west,south,east,north` = **`27.2,36.3,29.7,37.6`** (WGS84 / SRID 4326, `2.5° × 1.3°`).
- **Sınıflandırma:** `PILOT_REQUEST_BBOX`. Resmî Muğla idari sınırı, araştırma AOI'si, 5/10 km üretim grid'i veya uydu gözlem kapsaması maskesi **değildir**.
- Ülke çapında (`> 5°`) sorgular kod ve doğrulama düzeyinde reddedilir.

## Credential ve ağ güvenliği

- `AFET360_NASA_FIRMS_MAP_KEY` yalnızca yerel `.env` dosyasından `SecretStr` olarak okunur.
- `redact_firms_url()` path segmentindeki anahtarı `/[REDACTED]/` ile maskeler. Veritabanı `ck_firms_receipt` kısıtı `request_url_redacted LIKE '%/[REDACTED]/%'` şartını zorlar; `request_signature` yalnızca maskelenmiş URL üzerinden hesaplanır.
- Ortak `ProviderHttpClient` DNS/genel IP doğrulaması, TLS sertifika ve hostname kontrolü, redirect reddi, 2 MiB gövde sınırı, HTTP 200 içi hata metni ayrıştırması (`Invalid MAP_KEY` → `CONFIGURATION_ERROR`, kota aşımı → `RATE_LIMITED`) ve `Retry-After` kurallarını uygular.
- FIRMS istekleri sırasında taşıma katmanının ayrıntılı logları bastırılır. Anahtarı aynen içeren yanıt gövdeleri depolama öncesi reddedilir.
- Otomatik toplama (`AFET360_NASA_FIRMS_PILOT_ENABLED`, `AFET360_NASA_FIRMS_SCHEDULE_ENABLED`) varsayılan olarak kapalıdır. Önerilen schedule sıklığı 3 saat (`10.800 sn`, `day_range=1`, `retain_raw=false`); DB kısıtı en az 1 saat (`3.600 sn`) ve `retain_raw=false` zorunlu kılar. [Çalıştırma kılavuzu](OPERATIONAL_RUNBOOK.md) · [Gözlem veri modeli](WILDFIRE_OBSERVATION_MODEL.md)
