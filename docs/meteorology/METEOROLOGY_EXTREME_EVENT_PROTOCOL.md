# AFET360 — Tarihsel Şiddetli Hava Olayları Envanter Protokolü (MET-0)

**Kod Karşılığı:** `apps/api/afet360_api/meteorology/contracts.py` (`EventSourceRecordContract`, `CanonicalExtremeEventContract`, `EventDatePrecision`).

---

## 1. 13 Ayrı Envanter Kavramının Modellenmesi

Tarihsel şiddetli hava olayları tasarımında aşağıdaki kavramlar kesin olarak ayrılır:

1. `SourceDataset` & `SourceRevision`: Kaynak kimliği, sürüm, lisans ve erişim kanıtı.
2. `SourceReport` (`EventSourceRecordContract`): Tek bir sağlayıcıdan (MGM, AFAD, ESWD, akademik yayın) gelen ham bildirim.
3. `MeteorologicalObservation`: İstasyon/uydu/radar fiziksel ölçümü (etki bildirimi değildir).
4. `CandidateSevereWeatherEvent`: Uzlaştırma öncesi aday olay.
5. `CanonicalPhysicalEvent` (`CanonicalExtremeEventContract`): Aynı fiziksel fırtına/epizoda ait bir veya daha fazla kaynak kaydının birleştirilmiş kanonik kaydı.
6. `EventGeometry`: Nokta, yol (hortum izi) veya il/ilçe alanı; eksik geometri `null` kalır, `(0, 0)` veya il merkezine uydurulmaz.
7. `EventOccurrenceWindow`: Fiziksel oluş zamanı (`occurrence_start_utc`, `occurrence_end_utc`) ve tarih hassasiyeti (`EXACT_UTC`, `DAY`, `MONTH`, `YEAR`, `UNKNOWN`).
8. `ImpactReport`: İnsan, tarım veya altyapı etki bildirimi (eksik hasar değeri `0` yapılmaz).
9. `VerificationEvidence`: ESWD `QC0`/`QC0+`/`QC1`/`QC2` veya kurumsal doğrulama seviyesi.
10. `DuplicateRelation`: Birincil kaynak kayıtları ile mükerrer kayıtlar arasındaki izlenebilir bağ (çakışma yasaktır).
11. `ObservationCoverage`: Bölge ve dönem bazında gözlem ağı kapsamı (`UNKNOWN` varsayılan).
12. `ReportingBias`: Nüfus yoğunluğu, medya ilgisi ve kıyı/kırsal raporlama eşitsizliği notu.

---

## 2. Değişmez Envanter Kuralları

- **Toplu İstatistik ≠ Olay Kaydı:** MGM'nin yıllık raporlarındaki (ör. 2025 yılı `1.011` meteorolojik afet) toplu sayılar `is_aggregate_summary=true` olarak işaretlenir; bu sayılardan uydurma koordinat, tarih veya bireysel olay kaydı üretilmesi Pydantic sözleşmesiyle engellenir.
- **Çok İlçeli Tek Fırtına Kuralı:** Aynı sinoptik fırtınanın 5 ayrı ilçede raporlanması, otomatik olarak 5 bağımsız fiziksel meteorolojik olay sayılmaz; `CanonicalExtremeEventContract` altında tek kanonik olaya bağlanır.
- **Üç Ayrı Tarih Alanı:** `occurrence_date` (fiziksel oluş), `report_date` (bildirim) ve `publication_date` (yayımlanma) ayrı saklanır. `EventDatePrecision.UNKNOWN` kayıtlarında zaman damgaları `null` kalır.
- **Sıfır-Doldurma Yasağı:** Eksik geometri, tarih veya etki değeri hiçbir aşamada sıfıra çevrilmez.
