# AFET360 — AVALANCHE-8R Strict-as-of Zaman Bütünlüğü QA Raporu (`AVALANCHE_8R_STRICT_AS_OF_QA_REPORT`)

**Tarih:** 27 Aralık 2026 · **Yöntem Sürümü:** `av8r.model_verification.v2` · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. Sözleşme Sertleştirmesi (`AvalancheStrictAsOfEnvelope` & `evaluate_strict_as_of_envelope`)

1. **UTC Timezone-Aware Zorunluluğu:** Tüm zaman alanları (`observation_time_utc`, `event_time_utc`, `forecast_initialization_time_utc`, `valid_time_utc`, `target_valid_time_utc`, `publication_time_utc`, `revision_available_time_utc`, `retrieval_time_utc`, `information_cutoff_time_utc`) için `tzinfo is not None and utcoffset() == 0` zorunludur. Naive veya UTC dışı zamanlar `NON_UTC_OR_NAIVE_TIMESTAMP:<field>` ile reddedilir.
2. **Kaynak Türüne Göre Zorunlu Alanlar (`source_type`):**
   - `NWP_FORECAST`: `forecast_initialization_time_utc`, `valid_time_utc` veya `target_valid_time_utc`, `publication_time_utc`, `revision_available_time_utc`, `information_cutoff_time_utc`, boş olmayan `data_vintage_id`.
   - `OBSERVATION`: `observation_time_utc`, `publication_time_utc`, `revision_available_time_utc`, `information_cutoff_time_utc`, boş olmayan `data_vintage_id`.
   - `EVENT_INVENTORY`: `event_time_utc`, `publication_time_utc`, `revision_available_time_utc`, `information_cutoff_time_utc`, boş olmayan `data_vintage_id`.
   - `RETROSPECTIVE_REANALYSIS`: Kalıcı olarak `RETROSPECTIVE_REANALYSIS_NOT_PRE_EVENT_FORECAST` ile reddedilir (`RETROSPECTIVE_RESEARCH_ONLY`).
3. **Gelecek Hedef Zamanı vs Predictor Cutoff Ayrımı:** Tahmin doğrulamasında gelecekteki hedef zamanı (`target_valid_time_utc >= information_cutoff_time_utc`) geçerlidir; ancak tüm predictor erişilebilirlik zamanları (`forecast_initialization_time_utc`, `publication_time_utc`, `revision_available_time_utc`, `observation_time_utc`) `<= information_cutoff_time_utc` şartını sağlamak zorundadır.
4. **Reddedilen 8 İhlal Sınıfı:** Eksik yayın zamanı, eksik revision availability, boş vintage ID, cutoff sonrası forecast initialization, cutoff sonrası yayınlanmış forecast, geçersiz zaman sıralaması (`init > valid`, `pub < init`, `rev < pub`, `pub < obs`, `retrieval < pub`), cutoff sonrası gözlem verisi ve retrospektif reanalysis verisinin operasyonel tahmin gibi kullanılması.

## 2. Gerçek AV-5R ERA5-Land Arşivi Denetimi (Sıfır Sabit Tarih)

AV-8R V2 pipeline'ı önceki sabit `2020-02-04` / `2020-02-10` örneklerini kaldırmış ve AV-5R'deki **4 gerçek CDS kaynak revizyonunu** (`cds_source_revisions`) doğrudan artifact metadata'sından okuyarak denetlemiştir:

- **Denetlenen gerçek CDS revizyon sayısı:** `4`
- **Strict-as-of uygun sayı:** `0/4`
- **Sınıflandırma:** `4/4 RETROSPECTIVE_RESEARCH_ONLY` (`is_synthetic_example=false`)
- **Gerçek red gerekçeleri:** `RETROSPECTIVE_REANALYSIS_NOT_PRE_EVENT_FORECAST`, `MISSING_PUBLICATION_TIME_RETRIEVAL_CANNOT_SUBSTITUTE`, `MISSING_REVISION_AVAILABLE_TIME`, `OBSERVATION_AFTER_INFORMATION_CUTOFF`.
- Testlerde kullanılan tüm sentetik NWP örnekleri `is_synthetic_example=true` bayrağıyla ayrılmıştır.
