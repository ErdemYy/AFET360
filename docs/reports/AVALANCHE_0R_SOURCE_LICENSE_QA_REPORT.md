# AFET360 — AVALANCHE-0R Kaynak ve Lisans Güvenliği QA Raporu (`AVALANCHE_0R_SOURCE_LICENSE_QA_REPORT`)

**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`  
**Kapsam:** `apps/api/afet360_api/avalanche/source_registry.py`  
**Yeni Dış Transfer:** `0 B`

## 1. Denetim Bulgusu (AV-0 Öncesi Fallthrough Riski)

AV-0 sürümündeki `is_avalanche_source_eligible_for_acquisition()` fonksiyonu yalnızca `BLOCKED_PERMISSION_REQUIRED` ve `production_ingestion_eligible=False` koşullarını eleyip kalan her durumu `ELIGIBLE_OPEN_VERIFIED` olarak döndürüyordu. Ayrıca `AUTH_AND_TERMS_REQUIRED` statüsündeki kaynaklara (ör. `modis_snow_cover_mod10a1`) hesap ve koşul onayı doğrulanmadan edinim izni veriliyordu.

## 2. AV-0R Allowlist ve Fail-Closed Sertleştirmesi

Her kaynak artık 7 bağımsız yönetişim alanıyla denetlenir:
1. `data_license` (boş olamaz)
2. `license_status` (`OPEN_VERIFIED`, `OPEN_WITH_SHAREALIKE`, `AUTH_AND_TERMS_REQUIRED` dışındaki her değer fail-closed reddedilir)
3. `acquisition_permission` (açık izin listesi)
4. `redistribution_permission` (açık erişim ile yeniden dağıtım izni ayrı değerlendirilir)
5. `authentication_status` (`NOT_REQUIRED`, `ACCOUNT_VERIFIED_LOCAL`, `ACCOUNT_REQUIRED_NOT_CONFIGURED`, `INSTITUTIONAL_PROTOCOL_REQUIRED`)
6. `terms_acceptance_status` (`NOT_REQUIRED`, `ACCEPTED_VERIFIED`, `NOT_ACCEPTED_OR_UNVERIFIED`, `WRITTEN_PERMISSION_REQUIRED`)
7. `production_ingestion_eligible` (`True` zorunlu)

Çelişkili kombinasyonlar (ör. `OPEN_VERIFIED` + `PERMITTED_WITH_SHAREALIKE_COMPLIANCE` veya `INSTITUTIONAL_RESTRICTED` + `production_ingestion_eligible=True`) ve bilinmeyen durumlar kesinlikle `False` (fail-closed) döner.

## 3. Before / After Kaynak Kapısı Karşılaştırması (14 Kaynak)

| Kaynak Kimliği | Lisans Statüsü | AV-0 Sonucu | AV-0R Sonucu | Değişim Gerekçesi |
| --- | --- | --- | --- | --- |
| `afad_tabb_avalanche_inventory` | `INSTITUTIONAL_RESTRICTED` | `BLOCKED` | `BLOCKED_NOT_PRODUCTION_ELIGIBLE` | Korundu (kurumsal protokol gerekli) |
| `mgm_snow_temp_wind_stations` | `INSTITUTIONAL_RESTRICTED` | `BLOCKED` | `BLOCKED_NOT_PRODUCTION_ELIGIBLE` | Korundu (kurumsal protokol gerekli) |
| `academic_turkiye_avalanche_inventories` | `ACADEMIC_CITATION_AND_PERMISSION_CHECK` | `BLOCKED` | `BLOCKED_NOT_PRODUCTION_ELIGIBLE` | Korundu (makale bazlı telif kontrolü) |
| `modis_snow_cover_mod10a1` | `AUTH_AND_TERMS_REQUIRED` | `ELIGIBLE` (hatalı) | **`BLOCKED_AUTH_NOT_VERIFIED:ACCOUNT_REQUIRED_NOT_CONFIGURED`** | **Düzeltildi:** NASA Earthdata hesabı/koşulu yerel doğrulanmadan edinim kapalı |
| `era5_single_levels_reanalysis` | `AUTH_AND_TERMS_REQUIRED` | `ELIGIBLE` | `ELIGIBLE_WITH_VERIFIED_ACCOUNT_AND_TERMS` | Yerel CDS hesabı + koşul kabulü açıkça doğrulandı |
| `era5_land_reanalysis` | `AUTH_AND_TERMS_REQUIRED` | `ELIGIBLE` | `ELIGIBLE_WITH_VERIFIED_ACCOUNT_AND_TERMS` | Yerel CDS hesabı + koşul kabulü açıkça doğrulandı |
| `openstreetmap_infrastructure` | `OPEN_WITH_SHAREALIKE` | `ELIGIBLE` | `ELIGIBLE_WITH_ODBL_SHAREALIKE_COMPLIANCE` | ODbL yeniden dağıtım koşulu eşleştirildi |
| Diğer 7 açık kaynak (`copernicus_dem_glo30`, `esa_worldcover_10m`, `geoboundaries_tur_adm1_81_provinces`, vb.) | `OPEN_VERIFIED` | `ELIGIBLE` | `ELIGIBLE_OPEN_VERIFIED` | 7 boyutlu allowlist doğrulandı |

## 4. Python / PostgreSQL Parity Planı

`av_0001_foundation.sql` geçmişi değiştirilmemiş; `authentication_status` ve `terms_acceptance_status` kolonları ile çapraz `CHECK` kısıtlarının additive SQL güçlendirmesi `av_0002_national_terrain` migration'ına planlanmıştır.
