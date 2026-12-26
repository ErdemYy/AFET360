# AFET360 — DROUGHT-8R Strict As-Of Temporal Envelope Raporu

- **Kural:** Yalnız `publication_year` strict-as-of yeterliliği sağlamaz; `publication_time + revision_available_time + information_cutoff_time + data_vintage_id` zorunludur.
- **World Bank / FAOSTAT Mevcut Serisi:** `RETROSPECTIVE_ARCHIVE` · `strict_as_of_eligible = False` (`MISSING_REVISION_AVAILABILITY_OR_PUBLICATION_TIMESTAMP_RETROSPECTIVE_ONLY`).
