# AFET360 Deprem Modülü — EQ-3 Faz Raporu (Aktif Faylar & Jeolojik Veri Altyapısı)

**Faz:** `EQ-3` · **Durum:** `REVIEW_REQUIRED` · **Tarih:** 2026-11-27  
**Branch:** `antigravity/earthquake-eq0-foundation` · **Draft PR:** `#7` · **Otomatik Toplama:** `DISABLED`

---

## 1. Kapsam ve Tamamlanan İşler

1. **EQ-2 Review Resolution & Kapanış (`81ae7f0`):** 230/230 payda muhasebesi, ayrıştırılmış metrikler (end-to-end recall `%93,02`, cluster-aware CI `%3,13`), `371` çapraz-sağlayıcı gerçek hard-negative denetimi (`0` yanlış birleştirme) ve EQ-4 `M >= 3.5` uyarısı tamamlanarak EQ-2 **`ACCEPTED / CLOSED`** konumuna getirildi ([EQ_2_REVIEW_RESOLUTION.md](EQ_2_REVIEW_RESOLUTION.md)).
2. **GEM GAF-DB Doğrulama ve Kontrollü Edinim:** `GEMScienceTools/gem-global-active-faults` (`56816508ad92fd6846dad1163b1c8c01376a2cd1`, `CC-BY-SA-4.0`, DOI `10.1177/8755293020944182`) kuru-çalıştırma ile doğrulanıp `10,16 MiB` (`< 50 MiB` bütçe) transferle gitignored `.local/research/earthquake/faults/gem-gaf-v1/` altına alındı. MTA, AFAD, KOERI ve EFEHR engelleri korundu.
3. **EQ-3 Fay Geometrisi & Jeodezik Yakınlık Motoru (`apps/api/afet360_api/earthquake/faults.py`):**
   - `ActiveFaultDataset`, `ActiveFaultSegment`, `FaultGeometryRevision`, `FaultSourceReference`, `FaultMeasurementUncertainty`, `FaultProximityResult`, `FaultDatasetReadiness` sözleşmeleri.
   - Değişmez `RAW_IMMUTABLE` ve ayrı `DERIVED_AOI_CLIPPED` geometriler, `eq3.outer_buffer.v1` (`0.5°`, `is_new_aoi=false`), lisans fail-closed kapısı.
   - Gerçek nokta-doğru WGS84 elipsoidal jeodezik yakınlık motoru (`pyproj.Geod` golden-section search, `< 1 m` hassasiyet, tek UTM zonu yok, köşe-tabanlı kısayol yok) ve `OK` / `BOUNDARY_LIMITED` / `INSUFFICIENT_FAULT_COVERAGE` sınır etkisi tespiti.
4. **Eklemeli Değişmez PostGIS Migration (`eq3_earthquake_active_faults`):**
   - 4 yeni değişmez tablo + 2 GiST mekânsal indeks + 8 immutability trigger (`science`: `37` tablo, `87` science trigger / `101` toplam trigger) + GEM `data_sources`/`source_datasets` seed.
5. **7 Salt-Okunur EQ-3 API Uç Noktası (`routes.py`, 19 mevcut uç nokta korundu -> toplam 26):**
   - `/faults/readiness`, `/faults/datasets`, `/faults/segments`, `/faults/segments/{segment_id}`, `/faults/segments/{segment_id}/provenance`, `/faults/geojson` (sınırlı bbox, `limit <= 500`, `<= 2 MiB`, `CC-BY-SA-4.0` atfı), `/canonical-events/{canonical_event_id}/fault-proximity`.
6. **Gerçek Ege Pilotu:** `13.696` global özellikten `215` tamponlu Ege segmenti (`181` Ege AOI, `47` Muğla offshore, `11.211,35 km`), 4 büyük tarihsel deprem + `11.026` canonical olay toplu 2B yüzey yakınlık hesabı (`32,16 s`, `173,84 MiB` RAM; `10.793 OK`, `233 BOUNDARY_LIMITED`, `eq_h3_proven = false`).

---

## 2. Kapsam Dışı Tutulanlar & Güvenlik Sınırları

- **EQ-4+ uygulanmadı:** Gutenberg–Richter, $M_c$ haritası, ETAS, DBSCAN/HDBSCAN, PSHA, deprem tahmini veya risk skoru yok.
- **Frontend donduruldu:** `apps/web/` altında `0` dosya değişikliği.
- **Wildfire izolasyonu korundu:** Ana worktree (`C:\Users\Erdem\Documents\AFET360`), `.venv`, `.env`, Docker volume'ları, `.local/research/wildfire/` ve Wildfire PR `#6` değiştirilmedi.
