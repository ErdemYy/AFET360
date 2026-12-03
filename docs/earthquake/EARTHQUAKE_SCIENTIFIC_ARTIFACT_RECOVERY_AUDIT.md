# AFET360 — Deprem Bilimsel Artefakt Kurtarma Denetimi (EQ-BE1)

- **Faz:** EQ-BE1 (Scientific Backend Recovery, Persistence and Completion)
- **Başlangıç Doğrulanmış HEAD:** `298b5717bddf5d7e1b4780ea71ba40c5478e3871`
- **Önceki Backend Freeze Referansı:** `0ad7dd10d52866acf09bddf8c080e9d808497d3d`
- **Yerel Arşiv Konumu:** `.local/research/earthquake/` (salt-okunur doğrulanmış; Git ve Graphify kapsamı dışındadır)
- **Otomatik Harici Toplama:** `DISABLED`

---

## 1. Yerel Arşiv Keşfi ve Sınıflandırma Matrisi

Tüm yerel arşiv dosyaları SHA-256 özeti, boyut, bilimsel algoritma sürümü, snapshot kimliği, şema uyumu ve veri hakları açısından denetlenmiştir.

| Artefakt / Dosya | Boyut (bayt) | SHA-256 (ilk 16) | Snapshot / AOI | Sınıflandırma | Hak / Politika | Kurtarma Yöntemi |
| --- | ---: | --- | --- | --- | --- | --- |
| `eq2-aegean-v1/provider_records.ndjson` | 24.742.568 | `77f4fdd507f5a0e0` | `eq2-aegean-v1` / `eq-aoi-aegean-v1` | `EXACT_PAYLOAD_AVAILABLE` | EMSC `CC-BY-4.0`, USGS `Public Domain`, ISC ham `FAIL_CLOSED_EXCLUDED` (`7.953`) | Doğrudan doğrulamalı replay (`11.629` izinli → `11.026` kanonik) |
| `eq4-mugla-offshore-lowmag-v1/provider_records.ndjson` | 57.955.370 | `817d6c54e4d26bb9` | `eq4-mugla-offshore-lowmag-v1` / `eq-aoi-mugla-offshore-v1` | `EXACT_PAYLOAD_AVAILABLE` | ISC ham `41.916` hariç; `LOCAL_RESEARCH_ONLY` | Doğrudan doğrulamalı replay (`43.872` kanonik) |
| `eq4-mugla-offshore-lowmag-v2/provider_records.ndjson` | 84.635.763 | `90646b2cf41412f5` | `eq4-mugla-offshore-lowmag-v2` / `eq-aoi-mugla-offshore-v1` | `EXACT_PAYLOAD_AVAILABLE` | ISC ham `41.916` hariç; `LOCAL_RESEARCH_ONLY` | Doğrudan doğrulamalı replay (`48.934` kanonik) |
| `eq4-mugla-offshore-lowmag-v2/canonical_events.ndjson` | 46.344.960 | `348906de1166d7cb` | `eq4-mugla-offshore-lowmag-v2` | `EXACT_PAYLOAD_AVAILABLE` | `LOCAL_RESEARCH_ONLY` | `reconcile_catalog` çıktısıyla 1:1 doğrulandı |
| `faults/gem-gaf-v1/gem_active_faults_harmonized.geojson` | 10.622.730 | `37babb516edfac22` | `gem-gaf-db-harmonized-v1` | `EXACT_PAYLOAD_AVAILABLE` | `CC-BY-SA-4.0` (GEM GAF-DB atıfı zorunlu) | Doğrudan doğrulamalı replay (`215` segment, `430` geometri revizyonu) |
| `faults/gem-gaf-v1/eq3_pilot_summary.json` | 8.311 | `5bc28300898474cc` | `eq2-aegean-v1` | `VERIFIED_ARCHIVE_SUMMARY_ONLY` → `REPRODUCIBLE_FROM_VERIFIED_LOCAL_INPUT` | `LOCAL_RESEARCH_ONLY` | Doğrulanmış yerel `eq2-aegean-v1` + GEM ile `11.026` 2B WGS84 yakınlık yeniden üretildi (EQ-7R checksum `b71e6e6e...` birebir eşleşti) |
| `eq4_scientific_analytics_summary.json` & `eq4_v2_reassessment_summary.json` | 78.029 / 19.990 | `85161e0f1bfe64a1` / `f18565bc6850755b` | 3 snapshot | `VERIFIED_ARCHIVE_SUMMARY_ONLY` → `REPRODUCIBLE_FROM_VERIFIED_LOCAL_INPUT` | `LOCAL_RESEARCH_ONLY` | Özet JSON'lar tam MFD/derinlik/oran/hücre payload'ını taşımıyor; doğrulanmış yerel katalog girdileriyle 3 analiz + 12 $M_c$ + 3 GR + 15 mekânsal hücre yeniden üretildi (EQ-7R checksum `bca698c5...` birebir eşleşti) |
| `eq5_scientific_studies_summary.json` | 25.408 | `e09be886a9f88c08` | `eq2-aegean-v1` | `VERIFIED_ARCHIVE_SUMMARY_ONLY` → `REPRODUCIBLE_FROM_VERIFIED_LOCAL_INPUT` | `LOCAL_RESEARCH_ONLY` | Özet JSON 162 küme ve 15.026 üyelik satırını taşımıyor; doğrulanmış yerel `eq2-aegean-v1` ile ST-DBSCAN (`107` küme, `6.834` gürültü, max `928`), DBSCAN, Exact Prim HDBSCAN (`N=2000`), kararlılık, KDE, Moran's I ve fay-küme ilişkisi yeniden üretildi (EQ-7R checksum `66f3c2d8...` birebir eşleşti) |
| `eq6_scientific_studies_summary.json` — Samos kohortu | 62.691 | `6f5b0406850151a3` | `eq2-aegean-v1` | `IDENTITY_MISMATCH` → `REPRODUCIBLE_FROM_VERIFIED_LOCAL_INPUT` | `LOCAL_RESEARCH_ONLY` | Eski EQ-6 `60 km` (`184`) vs EQ-7R `70 km` (`186`) aynı `sequence_id` üzerinde çarpıştı; eski artefakt korundu, çakışmasız `2020_Samos_Izmir_M3.5_R70km_v2` üretildi |
| `eq6_scientific_studies_summary.json` — Holdout özetleri | 62.691 | `6f5b0406850151a3` | 5 kohort | `INCOMPATIBLE_SCHEMA` → `REPRODUCIBLE_FROM_VERIFIED_LOCAL_INPUT` | `LOCAL_RESEARCH_ONLY` | Eski özetlerde `etas_evaluation_semantics` ve `fixed_origin_multistep_forecast` eksik; 5 kohort için `[0.1, 30]` / `(30, 90]` koşullu ardışık değerlendirme yeniden üretildi |
| `eq6_scientific_studies_summary.json` — Eski GMM senaryoları | 62.691 | `6f5b0406850151a3` | `eq2-aegean-v1` / `mugla-v2` | `INCOMPATIBLE_SCHEMA` & `IDENTITY_MISMATCH` → `REPRODUCIBLE_FROM_VERIFIED_LOCAL_INPUT` | `LOCAL_RESEARCH_ONLY` | Eski EQ-6 anahtarları (`2017_bodrum_kos_asb14_rock`) ve eksik `is_illustrative_parametric_distances` alanı güncel EQ-7R sözleşmesiyle uyumsuz; 3 ASB14 senaryosu yeniden üretildi (EQ-7R checksum `80d51e9c...` birebir eşleşti) |
| ESHM20 DataCite DOI metadata & 2 PGA aşılma tanımı | Kod / DOI | `10.12686/eshm20-main-datasets` | `eq-aoi-aegean-v1` | `EXACT_PAYLOAD_AVAILABLE` | `METADATA_VERIFIED_CC_BY_4_0` | Kalıcı `science.earthquake_hazard_research_records` tablosuna aktarıldı; `hazard.efehr.org` `BLOCKED_TLS_CHAIN` korunur |
| Sayısal ESHM20 tehlike eğrileri / rasterları | — | — | — | `SOURCE_RIGHTS_BLOCKED` / `MISSING_ARTIFACT` | EFEHR `BLOCKED_TLS_CHAIN` | Uydurulmadı; EQ-BE3 kapsamına bırakıldı |
| EQ-4 ek alt-kohort duyarlılık analizleri (`MB_FAMILY`, `MW_FAMILY`, alt-dönemler) | `eq4_scientific_analytics_summary.json` | `85161e0f1bfe64a1` | Çeşitli | `VERIFIED_ARCHIVE_SUMMARY_ONLY` | `LOCAL_RESEARCH_ONLY` | Arşiv özeti olarak korunur; EQ-BE2 kapsamına bırakıldı |
| EQ-5 Muğla v2 4 ek kümelendirme ve yaklaşık HDBSCAN | `eq5_scientific_studies_summary.json` | `e09be886a9f88c08` | `eq4-mugla-offshore-lowmag-v2` | `VERIFIED_ARCHIVE_SUMMARY_ONLY` | `LOCAL_RESEARCH_ONLY` | Arşiv özeti olarak korunur; EQ-BE2 kapsamına bırakıldı |

---

## 2. Kurtarma vs. Yeniden Üretim Ayrımı

- **Doğrudan kurtarılan (Exact Payload Recovery):** 3 tarihsel katalog `provider_records.ndjson` dosyası (`40.710` izinli EMSC+USGS revizyonu, `103.832` snapshot-bazlı kanonik üyelik), GEM GAF-DB aktif fay geometrisi (`215` segment), ESHM20 DataCite DOI metadata'sı ve `2` PGA aşılma tanımı, ayrıca Codex'in yüklediği Muğla 3B arazi COG metadata'sı (`4` `raster_assets`).
- **Doğrulanmış yerel girdilerle yeniden üretilen (Reproducible Local Recomputation):** EQ-3 `11.026` Ege fay yakınlığı, EQ-4 `3` sismisite çalışması + `15` mekânsal tamlık hücresi, EQ-5 `3` kümelendirme çalışması (`162` küme, `15.026` üyelik) + kararlılık + KDE + Moran's I + fay-küme ilişkisi, EQ-6 `5` retrospektif holdout değerlendirmesi, çözülmüş Sisam `2020_Samos_Izmir_M3.5_R70km_v2` kohortu ve EQ-7R `3` ASB14 GMM senaryosu.
- **Bit-birebir deterministik doğrulama:** EQ-3 yakınlık (`b71e6e6e...`), EQ-4 analiz (`bca698c5...`), EQ-5 kümelendirme (`66f3c2d8...`) ve EQ-7R tehlike/GMM (`80d51e9c...`) SHA-256 içerik özetleri EQ-7R dondurulmuş kanıtlarıyla **%100 birebir eşleşmiştir**.
- **Fixture kuralı:** Hiçbir sentetik fixture verisi `OBSERVED` bilimsel kayıt olarak kaydedilmemiştir.
