# AFET360 — FL-2A Kaynak Atfı ve Veri Kökeni (Provenance)

**Tarih:** 14 Aralık 2026  

| `source_id` | Kurum | Sürüm / Yayın | Lisans | Zorunlu Atıf | Erişim / Edinim Tarihi (UTC) |
| --- | --- | --- | --- | --- | --- |
| `dfo_global_flood_records_2026` | Dartmouth Flood Observatory (DFO) | `v0.9.0` (`2026-03-28`, DOI `10.5281/zenodo.19288171`) | **CC0 1.0 Universal** (`LICENSE.txt` doğrulamalı) | DFO - Flood Observatory (2026). *Global Flood Records (v0.9.0)*. Zenodo. https://doi.org/10.5281/zenodo.19288171 | `2026-12-14T16:17:04Z` |
| `cems_rapid_mapping` | Copernicus Emergency Management Service (EC JRC) | Public API v1 (canlı kamu dizini) | Copernicus EMS On-Demand Mapping Terms & Conditions | European Union, Copernicus Emergency Management Service — Rapid Mapping (public activations). | `2026-12-14T16:19:15Z` |
| `dfo_global_flood_db` | Cloud to Street / DFO | v1 (`2000–2018`, 913 MODIS 250 m olay) | **CC BY-NC 4.0** (ticari olmayan kullanım) | Tellman, B. et al. (2021). *Satellite imaging reveals increased proportion of population exposed to floods*. Nature, 596, 80–86. | `2026-12-14T16:17:40Z` (yalnız `README_GFD.pdf`) |


---

> [!IMPORTANT]
> **FL-2C Düzeltme Notu (2026-12-15, Revizyon `FL-2C-v1` — Önceki İfadeleri Geçersiz Kılar):**
> - `dfo_global_flood_records_2026` için Zenodo API metadata (`cc-by-4.0`, Version DOI `10.5281/zenodo.19288171`, Concept DOI `10.5281/zenodo.19288170`) ile paket içi `LICENSE.txt` / `CITATION.cff` (`CC0 1.0 Universal`) arasındaki lisans çelişkisi tespit edildi. Fail-closed kuralıyla statü **`LICENSE_REVIEW_REQUIRED`**, `production_ingest_allowed = False` olarak güncellendi.
> - CEMS `EMSR364` ve `EMSR277` kayıtlarında `eventTime = NULL` olduğu için `activationTime` artık `start_time` yerine ikame edilmez (`start_time = NULL`, `time_precision = UNKNOWN`).
> - Ayrıntılar: `docs/reports/FL_2C_EVENT_TIME_AND_SOURCE_PROVENANCE_REPORT.md`.
