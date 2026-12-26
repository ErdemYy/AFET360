# AFET360 — DROUGHT-8 DROUGHT-9 Model-Ready Dataset ve Label Hazırlık Raporu

- **Label Sınıfları:** `OBSERVED_IMPACT`, `CONFIRMED_NO_IMPACT`, `UNOBSERVED`, `UNKNOWN`.
- **Kritik Kural:** Eksik veya gözlemlenmemiş (`UNOBSERVED`/`UNKNOWN`) kayıt asla negatif örnek (`0`) sayılmaz (`is_negative_example=false`).
- **Strict As-Of Koruması:** `publication_year` eksikse veya `publication_year > as_of_year` ise `as_of_eligible=false`.
- **ML Durumu:** `MODEL_NOT_TRAINED` · `NOT_MODEL_READY`.
