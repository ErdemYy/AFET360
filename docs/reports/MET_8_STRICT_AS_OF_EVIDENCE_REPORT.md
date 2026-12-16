# AFET360 — MET-8 Strict As-Of Yayın Kanıtı Raporu

**Tarih:** 2026-12-16 | **Politika:** Fail-Closed (`STRICT_AS_OF_PERMITTED_EVIDENCE`)

- 7 yayın kanıtı sınıfı ayrılmıştır: `VERIFIED_PROVIDER_FIRST_PUBLICATION`, `OBSERVED_AVAILABLE_AT`, `OBJECT_REVISION_LAST_MODIFIED`, `PROVIDER_PUBLICATION_SCHEDULE`, `ESTIMATED_PUBLICATION_TIME`, `RETRIEVED_AT_ONLY`, `UNKNOWN_PUBLICATION_EVIDENCE`.
- **S3 / HTTP `Last-Modified` Sınırı:** Nesnenin son değiştirilme zamanıdır; geriye dönük ilk yayın kanıtı değildir. Bu nedenle MET-8'de indirilen `24` GFS+GEFS retrospektif smoke varlığının tamamı `OBJECT_REVISION_LAST_MODIFIED` sınıfında kaydedilmiş ve **`strict_as_of_eligible = 0 / 24`** (fail-closed) olarak korunmuştur.
- Wildfire WF-4A arşivindeki `strict_as_of_eligible = 0` sınırı da değiştirilmeden korunmuştur. Strict `as-of` uygunluğu yalnızca prospektif `OBSERVED_AVAILABLE_AT` veya doğrulanmış sağlayıcı ilk yayın kaydı (`<= decision_cutoff_utc`) ile açılır.
