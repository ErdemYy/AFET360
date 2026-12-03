# AFET360 — EQ-BE2 Gelişmiş Coğrafi ve Bilimsel Backend Raporu

- **Tarih:** 3 Aralık 2026
- **Aktif Ajan:** Google Antigravity
- **Dal & PR:** `antigravity/earthquake-eq0-foundation` · [Draft PR #7](https://github.com/ErdemYy/AFET360/pull/7)
- **EQ-BE1 Kapanış Commit'i:** `858fc37` (`EQ-BE1: ACCEPTED / CLOSED`)
- **Nihai Faz Durumları:** EQ-BE1 **`ACCEPTED / CLOSED`** · EQ-BE2 **`REVIEW_REQUIRED`** · EQ-BE3 / EQ-BE4 / EQ-9 **`NOT_STARTED`** · Frontend **`PRESERVED`** (`apps/web/` `0` dosya değişikliği) · Main merge `NOT_PERFORMED` · Public deployment `NOT_PERFORMED` · Otomatik toplama `DISABLED`

---

## 1. Zorunlu Soruların Kanıtlı Yanıtları

1. **EQ-BE1 resmen kapatıldı mı?**
   - **Evet.** [EQ_BE1_CLOSURE_REPORT.md](EQ_BE1_CLOSURE_REPORT.md) ve [PROJECT_STATUS.md](../PROJECT_STATUS.md) ayrı mantıksal commit (`858fc37`) ile `ACCEPTED / CLOSED` olarak kapatıldı (exact HEAD `019234cc`, Review CI `47095329513` ve Push CI `47095322085` SUCCESS).
2. **Atlas hangi gerçek server-side filtreleri destekliyor ve exact filtered count doğrulandı mı?**
   - `GET /api/v1/earthquakes/canonical-events` artık geriye dönük uyumlu olarak `bbox` (WGS84, antimeridyen `west > east` → `HTTP 422`), `start`/`end` UTC yarı-açık `[start, end)`, `min/max_magnitude`, `magnitude_type` (aile veya tam tip), `min/max_depth_km`, `unknown_depth` (`include`/`exclude`/`only`), `provider` + `provider_scope` (`preferred` / `any_contributing` JSONB containment ile sıfır çift sayım), deterministik keyset `cursor` (`origin_time DESC, canonical_event_id ASC`), `statement_timeout=8000ms` ve kesin `total_filtered_count` (`48.934` Muğla v2, `16.661` bbox, `23.570` sağlayıcı+derinlik, `365` birleşik, `0` boş) destekler. [EARTHQUAKE_ATLAS_ADVANCED_QUERY_CONTRACT.md](../earthquake/EARTHQUAKE_ATLAS_ADVANCED_QUERY_CONTRACT.md)
3. **Tam katalog zaman histogramı hazır mı ve query performansı/indeks sonuçları nedir?**
   - **Evet.** `GET /api/v1/earthquakes/canonical-events/temporal-aggregation` (`hour`/`day`/`week`/`month`/`year`, `max_buckets <= 2000`) Ege (`414` ay, toplam `11.026`, `reconciled=true`, p50 `46.96 ms`) ve Muğla v2 (`203` ay, toplam `48.934`, `reconciled=true`, p50 `53.94 ms`) üzerinde doğrulandı. İki yeni bileşik indeks (`ix_eq_canonical_run_time_id`, `ix_eq_canonical_run_lat_lon`) ile `EXPLAIN ANALYZE` bbox+zaman sayfa süresi **`0.128 ms`**, 48.934 olaylık UTC aylık agregasyon **`18.280 ms`**.
4. **Kaç Tinti–Mulargia ve temporal $M_c$ sonucu kalıcılaştırıldı?**
   - **`3`** Tinti–Mulargia ayrık MLE kestirimi (`eq2-aegean-v1`: `1.8508`, Muğla v1: `1.1436`, Muğla v2: `1.0765` — mevcut Aki–Utsu kayıtları korunarak) ve **`30`** örtüşmeyen çok pencereli zamansal $M_c(t)$ kaydı (`15` Ege + `15` Muğla v2; `MAXC`, `GFT_90`, `MBS`).
5. **Approximate HDBSCAN hangi gerçek cohort üzerinde çalıştırıldı ve benchmark sonuçları nedir?**
   - `eq2-aegean-v1` `N = 2.000` benchmark: Exact Prim (`41` küme, `0.3180` gürültü, `0.922 s`, `3.45 MiB`) vs Approximate Sparse KNN-MST (`40` küme, `0.3155` gürültü, `1.219 s`, `5.83 MiB`) → **`ARI = 0.9850` · `AMI = 0.9897`**.
   - Büyük gerçek kohort (`eq2-aegean-v1`, **`11.026` olay**): `117` küme, `3.112` gürültü (`%28.22`), `7.312 s`, tepe RAM `34.01 MiB` (`APPROXIMATE_SPARSE_KNN_MST`, mevcut `N=2000` kesin Prim korundu, `?include_approximate=true` ile erişilir).
6. **Kaç cluster member/noise geometry kullanılabilir ve ikinci fay null modeli doğrulandı mı?**
   - Toplam `4` kümelendirme çalışmasında **`26.052`** üye/gürültü kaydı (`/clustering/runs/{run_id}/members-geojson` ve `/clustering/clusters/{cluster_id}/details`) gerçek kanonik geometriyle kullanılabilir.
   - İkinci null model **`HOMOGENEOUS_SPATIAL_POISSON`** (`seed = 20261203`, `2.000` alan-tekdüze AOI noktası, `199` permütasyon): gözlenen medyan `7.318 km`, null medyan `12.156 km`, etki **`-4.838 km`**, $p = \mathbf{0.005}$ (Bonferroni $\alpha = 0.025$), `EQ-H3 = PARTIALLY_SUPPORTED` (2B yüzey izi, nedensellik değildir).
7. **Kaç aftershock cohort/member kaydı ve gözlenen zaman serisi mevcut?**
   - `5` kohort (`4` fiziksel ana şok, Sisam v2 dahil) için **`6.656`** aday üye satırı (`3.898` uygun + `2.758` $M_c$ altı, ana şok hariç) ve **`15`** gözlenen artçı zaman serisi (`5` kohort × `DAILY_1D`, `THREE_DAY_3D`, `SIX_HOUR_6H`; `DAILY_1D` toplamları 5/5 kohortta model kohortlarıyla birebir uzlaşır).
8. **Kaynak köken zinciri hangi kapsamda doğrulandı?**
   - `GET /api/v1/earthquakes/provenance/lineage` 3 snapshot'ı gerçek FK/manifest kimlikleriyle (`EMSC`/`USGS` `VERIFIED_LINK`, `ISC` `RIGHTS_RESTRICTED`) aşağı akış analiz, kümelendirme, dizi ve değerlendirme kimliklerine bağlar (AOI çıkarımı yapmaz).
9. **Kaç yeni endpoint ve migration oluştu?**
   - **`8`** yeni salt-okunur GET uç noktası (toplam `71` = `63` korunan + `8` eklemeli EQ-BE2) + `/canonical-events` ve `/clustering/runs` üzerinde geriye dönük uyumlu eklemeli parametreler.
   - **`1`** geri alınabilir Alembic migrasyonu: `eq_be2_advanced_backend` (`3` yeni değişmez tablo + `6` tetikleyici + `2` bileşik Atlas indeksi).
10. **Mevcut frontend, 28/28 Edge, restart kalıcılığı, veri hakları, kaynak kullanımı, Graphify ve CI durumu nedir?**
    - `apps/web/` altında **`0`** değişiklik; **28/28 Earthquake Edge PASS**; kontrollü PostGIS restart sonrası **`31/31` tablo ve `14/14` SHA-256 özeti %100 eşleşti**; ISC `LOCAL_RESEARCH_ONLY / PUBLIC_SERVING_FAIL_CLOSED_REQUIRED` korundu; başlangıç `2.42 / 15.25 GB` serbest RAM ve `173.69 GB` boş disk altında sıralı yürütüldü; Graphify güncellendi; nihai exact HEAD CI sonuçları PR #7 üzerinde doğrulandı.
11. **Hangi işler hâlâ PARTIAL/BLOCKED ve EQ-BE3 kapsamı nedir?**
    - Sayısal ESHM20 PSHA tehlike eğrileri ve rasterları (EFEHR `BLOCKED_TLS_CHAIN`) **EQ-BE3 (`NOT_STARTED`)** kapsamındadır; yerel Phase 1A `55432` DB entegrasyon testleri ana worktree izolasyonu nedeniyle yerelde atlanıp GitHub Actions Linux CI'da tam çalıştırılır.
- **Graphify Artımlı Güncelleme:** `409` doğrulanmış kaynak (`0` eksik), `3.422` düğüm, `9.202` kenar, `193` topluluk; `graph.json` SHA-256 `675393676303c79ad7f9f8a55dd9206fb926981a3f6022a2e4a4d37895ee120f`, `scope-manifest.json` SHA-256 `91350b43b800ccdb3addaf0031352788e3c1e8919052166b50d611dc9009987f`.
