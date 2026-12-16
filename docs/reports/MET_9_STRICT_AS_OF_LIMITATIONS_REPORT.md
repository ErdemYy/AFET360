# AFET360 — MET-9 Strict As-Of Sınırlamaları ve Kapsam Ayrımı Raporu

## 1. Dört Ayrı Doğrulama Kapsamı

| Kapsam | Açıklama | MET-9 Pilot Durumu |
|--------|----------|--------------------|
| `HISTORICAL_ARCHIVE_VERIFICATION` | 2023–2024 AWS NODD arşivinden indirilen geçmiş koşular | **AKTİF** (440 GRIB2 mesajı, `strict_as_of_eligible = false`) |
| `STRICT_AS_OF_VERIFICATION` | İlk yayın zamanı değişmez kanıtla doğrulanmış koşular | **0 kayıt** (S3 `Last-Modified` ilk yayın kanıtı değildir) |
| `PROSPECTIVE_VERIFICATION` | Canlı erişilebilirlik anında yakalanıp hash'lenmiş koşular | **0 kayıt** (bkz. `METEOROLOGY_PROSPECTIVE_CAPTURE_PLAN.md`) |
| `SYNTHETIC_METHOD_VALIDATION` | Analitik formül doğrulama birim testleri | **AKTİF** (`test_met9_verification_calibration.py`) |

## 2. Korunan Checkpoint'ler

- **MET-8 NWP Pilotu:** `0/24` strict as-of (korundu).
- **MET-9 Doğrulama Pilotu:** `0/440` strict as-of (`HISTORICAL_ARCHIVE_VERIFICATION`).
- **Wildfire WF-4A GFS Arşivi:** 990/990 gün Muğla AOI, `strict_as_of_eligible = 0` (dokunulmadı, korundu).
- **ERA5 CDS Checkpoint:** Tmax smoke (`27.686 B`, SHA-256 `3beb8b50...f89eb`) korundu; Tmin isteği `5c1d87e1-7f92-4246-9ead-00fc81c45d33` salt okunur kontrolde CDS tarafında `successful` durumuna geçmiş olarak gözlendi; MET-3 aktarım defteri (`75.273.766 B / 1,25 GiB`, `Smoke 1/3`, `Production 0/105`) değiştirilmeden korundu.
- **CAMS ADS:** `AUTH_REQUIRED / METADATA_ONLY` (yeni kimlik bilgisi oluşturulmadı).
