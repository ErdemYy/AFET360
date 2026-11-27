# AFET360 Deprem Modülü — EQ-4 Faz Raporu (Katalog Tamlığı ve Sismisite Analitiği)

**Faz:** `EQ-4` · **Durum:** `REVIEW_REQUIRED` · **Tarih:** 2026-11-27  
**Branch:** `antigravity/earthquake-eq0-foundation` · **Draft PR:** `#7` · **Otomatik Toplama:** `DISABLED`

---

## 1. Tamamlanan Kapsam

1. **EQ-3 Kapanışı (`6b0a410`):** CI `46038494269` (`19/19 PASS`), atlanan 1 testin (`test_eq3_isolated_postgis_persistence_immutability_and_api`) tespiti ve `AFET360_RUN_SCIENCE_DB_TESTS` düzeltmesi, hedefli jeodezik çapraz doğrulama tamamlanarak EQ-3 **`ACCEPTED / CLOSED`** konumuna alındı ([EQ_3_CLOSURE_REPORT.md](EQ_3_CLOSURE_REPORT.md)).
2. **Düşük Magnitüd Ek Katalog (`eq4-mugla-offshore-lowmag-v1`):** `eq-aoi-mugla-offshore-v1`, `2010–cutoff`, `M >= 2.0` için `21/21` paket (`0` hata), `9,44 MiB` ağ (`< 100 MiB`), `55,29 MiB` disk (`< 500 MiB`), `424,75 MiB` tepe RAM (`< 2 GiB`) ile `51.086` sağlayıcı kaydı (`ISC: 41.916`, `EMSC: 8.707`, `USGS: 463`) → `eq2.reconcile.v1` ile **`43.872` canonical olay** (`7.084` çok kaynaklı, `67` ambiguous). Mevcut `eq2-aegean-v1` ve `gem-gaf-db-harmonized-v1` korundu.
3. **EQ-4 İstatistiksel Sismoloji Motoru (`apps/api/afet360_api/earthquake/seismicity.py`):** 11 domain sözleşmesi, magnitüd ölçeği ayrımı, veri güdümlü bin genişliği, MFD, `MAXC` / `GFT_90` / `GFT_95` / `MBS`, acquisition censoring koruması, Aki–Utsu MLE + Shi–Bolt SE + deterministik IID ve zamansal blok bootstrap + $M_c$ duyarlılığı, zamansal/mekânsal $M_c$ (`eq4.spatial_grid.wgs84_deg.v1`), sismisite hızı (`2026_partial` korumalı), derinlik semantiği, inter-event time ve sentetik üreteç.
4. **Migration & 11 Salt-Okunur API Ucu:** `eq4_earthquake_seismicity_analytics` (`science` `41` tablo / `95` science trigger / `109` toplam trigger) + `/api/v1/earthquakes/analytics/*` (11 yeni uç, mevcut 26 uç korunarak toplam `37`).
5. **Bilimsel Sonuç:** `EQ-H2 = PARTIALLY_SUPPORTED` (Muğla offshore mekânsal $M_c$: `<= 2.0` iç → `3.1` GB açık deniz; `eq2-aegean-v1` `M >= 3.5` sansürlü). Frontend değişikliği `0`, EQ-5 `NOT_STARTED`.
