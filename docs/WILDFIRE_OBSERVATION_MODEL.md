# Orman yangını uydu gözlem veri modeli

Phase 2C mevcut `science.data_sources`, `science.source_datasets`, `science.source_revisions`, `science.provenance_records` ve `science.observations` tablolarını yeniden kullanır; ikinci bir gözlem veritabanı oluşturmaz. FIRMS'e özgü edinim makbuzları `operational.firms_ingestions` tablosunda, indekslenebilir VIIRS öznitelikleri `operational.firms_observation_attributes` tablosunda saklanır. [Veritabanı şeması](DATABASE_SCHEMA.md)

## Alan eşlemesi ve fiziksel semantik

| FIRMS CSV alanı | Depolama yeri | Semantik ve sınırlar |
| --- | --- | --- |
| `latitude`, `longitude` | `science.observations.location` (`POINT`, SRID 4326, GiST) | Nominal 375 m piksel merkezi; `[-90,90]` / `[-180,180]` ve pilot bbox içinde doğrulanır |
| `acq_date`, `acq_time` | `science.observations.observed_at` (`timestamptz`, UTC) | Sıfır dolgulu `HHMM` (`0035` → `00:35 UTC`); `retrieved_at + 15 dk` üzeri gelecek değer reddedilir |
| `satellite`, `instrument` | `science.observations.fire` + `firms_observation_attributes` | `instrument='VIIRS'`; farklı uydular ayrı korunur, yakın koordinatla birleştirilmez |
| `bright_ti4`, `bright_ti5` | `fire.brightness_temperature_k` (`ti4`) + `bright_ti4_k`, `bright_ti5_k` | I-4 / I-5 bant parlaklık sıcaklığı (Kelvin, `150–600 K`); çevre hava veya alev sıcaklığı değildir |
| `scan`, `track` | `scan_km`, `track_km` (`> 0`) | Tarama boyunca ve yörünge boyunca gerçek piksel boyutu (km) |
| `confidence` | `raw_confidence` + `confidence_class` (`LOW`/`NOMINAL`/`HIGH`) | Ölçek `VIIRS_375M_LNH`. `LOW` silinmez; `HIGH` = %100 yangın olasılığı değildir; bilinmeyen değer reddedilir |
| `frp` | `fire.fire_radiative_power_mw` + `frp_mw` (`>= 0`) | Piksel entegre yangın ışınım gücü (MW); toplam yanma enerjisi veya yanan alan değildir |
| `version`, `daynight`, `type` | `product_version`, `daynight` (`D`/`N`), `anomaly_type` (`0..3` SP) | Kaynak sürüm ve gece/gündüz etiketi korunur |

## Zaman, lineage ve deduplication

- `observed_at` uydu sensör edinim UTC zamanıdır; `retrieved_at` AFET360'ın HTTP yanıtını aldığı UTC zamanıdır. `published_at` ve `available_at` Area API ile kanıtlanamadığından `null`, `evidence=UNKNOWN` ve `as_of_eligible=false` kalır.
- Aynı kaynak, maskelenmiş istek imzası ve kanonik içerik SHA-256'sı aynı deterministik `SourceRevision` / `ProvenanceRecord` UUIDv5 kimliklerini üretir. `pg_advisory_xact_lock` ile eşzamanlı mükerrer yazım engellenir; çevrimdışı replay yeni bilimsel satır üretmez.
- Satır kimliği, koordinatları yuvarlamadan bütün normalize gözlem alanlarını kullanır. Aynı revizyondaki eş satırlar birleştirilir. Örtüşen farklı yanıtlarda aynı `external_id` farklı revizyonlarda yer alabilir. Gözlem API'sindeki adetler revizyon satırı sayısıdır. Tekil piksel veya olay istatistiği üretirken kaynak ve revizyon seçimi ayrıca tanımlanır.
- Geçerli fakat 0 sıcak nokta içeren header-only CSV yanıtı `EMPTY_VALID` olarak kaydedilir; geçersiz satırlar `rejected_row_count` altında izlenir ve sessizce değiştirilmez.
- Tüm veri satırları reddedildiyse kaynak durumu `INVALID_ROWS` olur. Uydu kodu ve işleme sürümü, istenen ürünle eşleşmelidir.

## ObservationCoverage — kritik bilimsel kural

NASA FIRMS Active Fire Area API yalnızca tespit edilen sıcak noktaları listeler. Boş yanıt (`accepted_row_count=0`) uydu geçişini, bulutsuz gökyüzünü, sensör kalitesini veya yangın yokluğunu **kanıtlamaz**.

- Bu fazda `science.observation_coverage` tablosuna otomatik kayıt yazılmaz ve **negatif eğitim etiketi (`OBSERVED_NEGATIVE`) üretilmez**.
- Tüm makbuzlar ve API yanıtları açıkça `coverage_status="UNKNOWN"` ve `negative_labels_generated=false` döndürür.
- Gerçek VIIRS swath / bulut gözlem maskesi edinimi açık bilimsel risk olarak korunur. [Bilimsel sınırlar](SCIENTIFIC_BOUNDARIES.md) · [Zaman semantiği](TEMPORAL_SEMANTICS.md)
