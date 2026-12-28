# AFET360 — FL-2R Lisans ve Kaynak Politikası Raporu

**Tarih:** 14 Aralık 2026  
**Ajan:** Google Antigravity  

---

## 1. Kaynak Bazlı Lisans ve Üretim Aktarım Politikası

| `source_id` | Lisans | Ticari Kullanım / Yeniden Dağıtım | Üretim Ingestion Kapısı |
| --- | --- | --- | --- |
| `cems_rapid_mapping` | Copernicus EMS On-Demand Mapping Terms & Conditions | Herkese açık aktivasyonlarda atıfla izinli; kısıtlı aktivasyonlar hariç | `READY_FOR_APPROVED_INGESTION` (İzinli) |
| `dfo_global_flood_db` | **`CC BY-NC 4.0`** (Tellman et al., 2021, *Nature* 596, 80–86) | **Ticari olmayan araştırma kullanımı only**; ticari yeniden dağıtım yasak | `METADATA_VERIFIED_ONLY` (yalnız non-commercial araştırma) |
| `dfo_global_flood_records_2026` | Zenodo `10.5281/zenodo.19288171` — `LICENSE.txt` doğrulamasına tabi | `LICENSE.txt` kesinleşmeden üretim aktarımına kapalı | `LICENSE_REVIEW_REQUIRED` (FL-2A `LICENSE.txt` incelemesine kadar **FAIL-CLOSED**) |
| `tr_afad_tabb` | Kamu kurumsal — açık yeniden dağıtım yok | Yasak | `UNAVAILABLE` (**FAIL-CLOSED**) |
| `tr_dsi_flood_records` | Kurumsal kısıtlı | Yasak | `RESTRICTED` (**FAIL-CLOSED**) |
| `tr_mgm_severe_events` | Kurumsal kısıtlı | Yasak | `RESTRICTED` (**FAIL-CLOSED**) |
| `copernicus_efas` | Copernicus / EFAS şartlı | Kısıtlı | `AUTH_REQUIRED` (**FAIL-CLOSED**) |
| `gdacs_flood_alerts` | İnceleme gerekli | İnceleme gerekli | `LICENSE_REVIEW_REQUIRED` (**FAIL-CLOSED**) |
| `cred_emdat` | EM-DAT Non-Commercial Academic | Yeniden dağıtım yasak | `AUTH_REQUIRED` (**FAIL-CLOSED**) |

---

## 2. Güvenli Ingestion Varsayılanları

- Ham CSV/JSON/GeoJSON adaptörleri hiçbir kaydı otomatik `is_production=True` yapmaz.
- `scripts/flood_fl2_seed_sources.py` varsayılan olarak `--dry-run` modunda çalışır ve veritabanına yazmaz.
- Gerçek veritabanına yazım yalnızca `--commit` ile; üretim kataloğuna terfi ise `--commit --allow-production-ingest` ile ve yalnızca `ALLOWED_PRODUCTION_INGEST_STATUSES` içindeki kaynaklar için gerçekleşir.


---

> [!IMPORTANT]
> **FL-2C Lisans Düzeltme Notu (2026-12-15):** `dfo_global_flood_records_2026` artık `READY_FOR_APPROVED_INGESTION` DEĞİLDİR; Zenodo API `cc-by-4.0` ile paket içi `LICENSE.txt`/`CITATION.cff` `CC0 1.0 Universal` çelişkisi nedeniyle fail-closed **`LICENSE_REVIEW_REQUIRED`** (`production_ingest_allowed = False`) statüsüne çekilmiştir. `ALLOWED_PRODUCTION_INGEST_STATUSES` yalnızca `READY_FOR_APPROVED_INGESTION` içerir.
