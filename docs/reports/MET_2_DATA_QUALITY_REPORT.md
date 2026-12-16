# AFET360 — MET-2 Veri Kalitesi ve 15 Boyutlu Kalite Kapısı Raporu

**Tarih:** 2026-12-16 · **Kaynak Kod:** `apps/api/afet360_api/meteorology/events.py` (`evaluate_met2_quality_gates()`).

| # | Kalite Boyutu | Durum | Açıklama |
| --- | --- | --- | --- |
| 1 | `source_identity` | `PASS` | Tüm ulusal/uluslararası kaynaklar doğrulanmış URL/DOI ile kayıtlı |
| 2 | `source_revision` | `PASS` | Kompozit `(dataset_id, revision)` FK bütünlüğü |
| 3 | `license_and_redistribution` | `PASS` | Fail-closed; ESWD, AFAD, MGM PDF ve AMS makaleleri izinsiz çekilmedi |
| 4 | `asset_checksum` | `PASS` | Metadata probları SHA-256 kayıtlı; izinsiz toplu dosya = `0` |
| 5 | `schema_validation` | `PASS` | 11 MET-2 PostGIS tablosu + Pydantic sözleşmeleri doğrulandı |
| 6 | `temporal_evidence` | `PASS` | `UNKNOWN` tarih `NULL`; yayın tarihi ≠ oluşum tarihi |
| 7 | `geographic_precision` | `PASS` | 8 hassasiyet sınıfı; ilçe merkezi `EXACT_REPORTED_POINT` reddedilir |
| 8 | `event_taxonomy` | `PASS` | 19 sınıf; `F` ≠ `EF`; dolu bilinmeyen çap ≠ `0` |
| 9 | `measurement_semantics` | `PASS` | Hasar ölçeğinden rüzgâr hızı uydurulmaz; istasyon aşımı ≠ afet olayı |
| 10 | `duplicate_assessment` | `NOT_ASSESSED` | Lisans kapısı nedeniyle toplu olay kaydı yok; şema hazır (`auto_merged=false`) |
| 11 | `impact_provenance` | `PASS` | Bilinmeyen etki `NULL`; farklı para birimi/fiyat yılı toplaması engelli |
| 12 | `aggregate_event_separation` | `PASS` | MGM toplamları `meteorology_aggregate_statistics` tablosunda izole |
| 13 | `observation_coverage` | `PARTIAL` | Açık ulusal olay kapsamı lisans engelli; negatif etiket = `0` |
| 14 | `reporting_bias` | `PASS` | Nüfus, medya, kırsal/kentsel ve arşiv yanlılığı açıkça modellenmiş |
| 15 | `scientific_reproducibility` | `PASS` | Deterministik birim testleri + izole CI PostGIS & recovery doğrulaması |
