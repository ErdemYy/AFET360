# AFET360 — AVALANCHE-7R Kabul Kapıları Matrisi (R01–R16)

**Tarih:** 27 Aralık 2026 · **Revizyon:** `av7r.v2` · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

| Kapı | Kriter | Durum | Gerçek Kanıt |
| --- | --- | --- | --- |
| **R01** | Kaynak artifact ve SHA-256 PASS | **PASS** | `6/6` OSM JSON + `WorldPop 2020 100 m` SHA-256 birebir eşleşti (`0 B` dış transfer) |
| **R02** | WorldPop kütle korunumu PASS | **PASS** | `EPSG:4326`, `-99999` NoData, `0` negatif / `0` non-finite, hücre-kesişim kütle korunumu birim testi PASS |
| **R03** | Örtüşen pilotlarda nüfus çift sayım koruması PASS | **PASS** | Doğrudan ulusal birleşim WorldPop hesabı + sentetik örtüşen pilot testi PASS (`delta = 0,000000`) |
| **R04** | Eksik raster ve sıfır nüfus ayrımı PASS | **PASS** | `COMPLETE`/`PARTIAL`/`NO_RASTER_SUPPORT (NULL)`/`VALID_ZERO_POPULATION` ayrımı birim testi ve gerçek veride PASS |
| **R05** | 28°–24° nüfus farkı gerçek kaynak üzerinden açıklanmış | **PASS** | `%96,83` (`+1.354,95 / +1.399,29`) Palandöken 4 native WorldPop BSGM hücresinden kaynaklandığı kanıtlandı |
| **R06** | OSM coverage ve inventory completeness ayrımı PASS | **PASS** | 5 statü uygulandı; Hakkâri Cilo `QUERY_SUCCESS_NO_MAPPED_ASSETS`; bbox vs dönen zarf ayrıldı |
| **R07** | Deterministik exposure ID ve revision ayrımı PASS | **PASS** | 10-eksenli ID (`4.280/4.280` benzersiz, `0` çakışma), kaynak vs varlık ID ayrımı, çatışma algılama testi PASS |
| **R08** | Bina ve ulaşım geometrisi QA PASS | **PASS** | `17` multipolygon iç halkası uygulandı, footprint/nokta ayrı, yol bireysel vs benzersiz uzunluk (`delta=0,00 m`) PASS |
| **R09** | 81 il × 4 senaryo × 2 analiz grubu PASS | **PASS** | Gerçek 81 il kesişimi (`10` kısmi pilot destekli, `71` `INSUFFICIENT_TERRAIN_SUPPORT`), il bazlı nüfus/altyapı üretildi |
| **R10** | Coğrafi kapsam paydaları PASS | **PASS** | AV-4R `%14,48`, AV-6R AOI `%0,0886` (`691,2381 km²`), AV-7 OSM `%0,1718` (`1.340,0360 km²`) + 4 senaryo zarfı ayrı |
| **R11** | Tarihsel konumsal belirsizlik ayrımı PASS | **PASS** | 5 sınıf uygulandı (`7 LOCATION_UNCERTAIN`, `4 MISSING_LOCATION`, `0` kesin başlangıç noktası) |
| **R12** | Tam V2 artifact ve deterministik round-trip PASS | **PASS** | V1 korundu; V2 8 tam grup (`560d5e98...`) ve round-trip `54c6ce1be2275162...` bit-birebir PASS |
| **R13** | V1–V2 gerçek sonuç karşılaştırması PASS | **PASS** | `AVALANCHE_7R_BEFORE_AFTER_REPORT.md` + V2 JSON `v1_vs_v2_before_after` bloğu doğrulandı |
| **R14** | Mevcut 122 GET API geriye uyumluluğu PASS | **PASS** | `test_av7_exposure_research.py` + `test_av7r_scientific_qa.py` 122/122 GET-only OpenAPI PASS |
| **R15** | Kaynak bütçesi ve regresyon testleri PASS | **PASS** | `0 B <= 10 MiB` transfer, `1,62 MiB <= 1 GiB` V2 disk, Peak RSS `515,86 MiB <= 2.048 MiB`, `apps/web/` = `0`, yerel Docker kapalı (`NOT_RUN`) |
| **R16** | Exact-head Full CI 19/19 PASS | **PENDING_PUSH** | PR #51'e additive commit push sonrası exact-head CI ile doğrulanacak |
