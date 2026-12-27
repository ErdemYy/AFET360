# AFET360 — AVALANCHE-7 Kabul Kapıları Matrisi (A01–A18)

**Tarih:** 27 Aralık 2026 · **Revizyon:** `av7.v1` · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

| Kapı | Kriter | Durum | Kanıt |
| --- | --- | --- | --- |
| **A01** | AV-6R kritik QA kapıları PASS | **PASS** | PR #50 HEAD `a9aaace5`, Exact-Head CI `52119863736` **19/19 PASS** |
| **A02** | Veri lisansı ve edinim izinleri PASS | **PASS** | ODbL-1.0 (OSM) & CC-BY-4.0 (WorldPop/geoBoundaries/WorldCover); kısıtlı kamu altyapısı `BLOCKED` |
| **A03** | Gerçek altyapı artifact provenance | **PASS** | 6 pilot Overpass + WorldPop 2020 100m SHA-256, URL, timestamp ve lisans kayıtlı |
| **A04** | OSM node/way/relation kimlikleri ve çift sayım koruması | **PASS** | `nat_exp_osm_*`, `4` relation üye yolu tekilleştirildi, `building:part` hariç |
| **A05** | Bina ve yapı geometri QA | **PASS** | `4.482` benzersiz bina (`4.475` footprint / `7` nokta), `0` bozuk geometri, `0` uydurma doluluk |
| **A06** | Gerçek ulaşım uzunluğu kesişim testi | **PASS** | `4.048` yol (`1.495,992 km`), gerçek metrik kesişim (`6,47–55,68 km`), tüneller ayrı (`0,00 m`) |
| **A07** | Nokta ile alan geometrisinin ayrılması | **PASS** | Bina nokta/footprint ve yerleşim nokta/poligon ayrı raporlandı |
| **A08** | Dört senaryo ayrı maruziyet hesapları | **PASS** | `ANGLE_28/24/20/18_RESEARCH` ayrı hesaplandı (`scenarios_summed_together=false`) |
| **A09** | Senaryo içi benzersiz varlık muhasebesi | **PASS** | Dissolve edilmiş `unary_union` ile her varlık senaryo başına en fazla 1 kez sayıldı |
| **A10** | Sınır sansürlü sonuç ayrımı | **PASS** | `COMPLETE_SUPPORT_RESEARCH_EXPOSURE` (`535` iç) vs `BOUNDARY_CENSORED_SENSITIVITY_EXPOSURE` (`643`) |
| **A11** | İl sınırı ve ulusal toplam muhasebesi | **PASS** | 81 il gerçek geometri kesişimi (`9` değerlendirilen / `72` `INSUFFICIENT_TERRAIN_SUPPORT`) |
| **A12** | Eksik altyapı verisinde fail-closed davranış | **PASS** | 72 değerlendirilmeyen ilde `NULL` / `INSUFFICIENT_TERRAIN_SUPPORT`; `0` maruziyet uydurulmadı |
| **A13** | Nüfus ürünü yoksa `NOT_AVAILABLE` | **PASS** | WorldPop 2020 100m ile kütle-korunumlu tahmin (`18,52–1.509,04`) + eksik rasterda `NOT_AVAILABLE` testi PASS |
| **A14** | Tarihsel olay ve modern envanter ayrımı | **PASS** | `11` AV-2R olayı `RETROSPECTIVE_PRESENT_DAY_EXPOSURE_OVERLAY`, `strict_as_of_eligible=false` |
| **A15** | Gerçek artifact deterministik yeniden üretim | **PASS** | `scientific_payload_sha256 = c067b87e...` iki koşturmada bit-birebir PASS |
| **A16** | Migration, API ve SELECT-only güvenliği | **PASS** | `av_0008_exposure_research` (`92` tablo, `0 BYTEA`, SELECT-only), `122` salt okunur GET API |
| **A17** | Kaynak bütçeleri | **PASS** | Smoke `0,175 MiB <= 20 MiB`, transfer `27,10 MiB <= 150 MiB`, disk `27,65 MiB <= 2 GiB`, RSS `491,93 MiB`, `0 B` DEM |
| **A18** | Exact-head Full CI 19/19 PASS | **PENDING_PUSH** | AV-7 Draft PR push sonrası exact-head CI ile doğrulanacak |
