# AFET360 — Deprem Kaynak Köken Zinciri (Source Provenance Lineage) Sözleşmesi (EQ-BE2)

- **Uç Nokta:** `GET /api/v1/earthquakes/provenance/lineage` (opsiyonel `?snapshot_label=...`)
- **Bağ Politikası:** `STRICT_FK_AND_MANIFEST_IDENTITY_ONLY_NO_AOI_INFERENCE` — iki kayıt yalnızca aynı AOI içinde olduğu için ilişkili kabul edilmez; yalnız gerçek FK, manifest `snapshot_label` ve değişmez SHA-256 kimlikleri kullanılır.

## 1. Doğrulanmış Köken Zinciri (`Snapshot → Acquisition → Source Revision → Canonical → Scientific Runs`)

- **3 Snapshot (`eq2-aegean-v1`, `eq4-mugla-offshore-lowmag-v1`, `eq4-mugla-offshore-lowmag-v2`):**
  - İzinli `EMSC` (`OPEN_CC_BY_4_0`) ve `USGS` (`PUBLIC_DOMAIN_USGS_AUTHORED`) edinim çalıştırmaları `VERIFIED_LINK` durumuyla, `raw_sha256`, `license_ref`, `attribution` ve `verified_at` ile bağlanır.
  - `ISC` (`isc-bulletin-text-v1`) ham satırları DB'de tutulmadığı için ayrı `restricted_sources` altında **`RIGHTS_RESTRICTED`** (`ACADEMIC_CITATION_REQUIRED`, `LOCAL_RESEARCH_ONLY; PUBLIC_SERVING_FAIL_CLOSED_REQUIRED`, DOI `10.31905/D808B830`) olarak açıkça bildirilir; hayali edinim kimliği üretilmez.
  - Aşağı akış bilimsel çalıştırma kimlikleri (`analysis_run_ids`, `clustering_run_ids`, `sequence_ids`, `evaluation_ids`) gerçek tablolardan sorgulanır.
