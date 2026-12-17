# AFET360 DROUGHT-0R — Kaynak Lisansı ve Edinim Yönetişimi QA Raporu

**Kod Referansı:** `apps/api/afet360_api/drought/source_registry.py` (`AcquisitionGovernanceContext`, `DroughtSourceGovernanceDecision`, `evaluate_source_acquisition_eligibility`, `evaluate_source_production_eligibility`, `is_source_eligible_for_acquisition`)

## Uygulanan 9 Boyutlu Fail-Closed Ayrımı

1. **`production_ingestion_eligible` Tek Başına İndirme İzni Vermez:** `AcquisitionGovernanceContext` olmadan hiçbir `AUTH_AND_TERMS_REQUIRED` veya harici kaynak yeni dış indirmeden geçemez.
2. **Ayrıştırılan 9 Hak/Durum:** `metadata_access_allowed`, `local_readonly_reuse_allowed`, `new_research_download_allowed`, `production_data_use_allowed`, `commercial_use_allowed`, `redistribution_allowed`, `auth_verified`, `user_approval_verified`, `provider_terms_accepted`.
3. **`REUSE_LOCAL_READONLY_ONLY` Koruması:** `noaa_ghcn_daily` ve `noaa_isd_global_hourly` yerel salt okunur yeniden kullanıma açıktır ancak yeni dış indirme fonksiyonundan (`new_research_download_allowed=False`) geçemez.
4. **`AUTH_AND_TERMS_REQUIRED` Koruması:** `user_approved`, `auth_valid`, `dataset_terms_accepted` ve `budget_available` dördü birden `True` olmadan fail-closed reddedilir.
5. **`NON_COMMERCIAL_FREE_VERIFIED` Koruması:** `fao_asis` (`CC BY-NC-SA 3.0 IGO`) ve `eca_d_e_obs` için `commercial_use_allowed=False` ve `production_data_use_allowed=False` zorunludur.
6. **Sır/Credential Koruması:** Hiçbir API anahtarı veya token sicile ya da Git'e yazılmaz.
