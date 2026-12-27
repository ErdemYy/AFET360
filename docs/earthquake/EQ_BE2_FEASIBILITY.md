# AFET360 — EQ-BE2 Fizibilite ve Kapsam Önerisi

- **Durum:** **`NOT_STARTED`** (Kullanıcı açık başlangıç onayı olmadan başlatılmaz)
- **Ön Koşul:** EQ-BE1 kabulü (`REVIEW_REQUIRED` → kullanıcı incelemesi)

---

## 1. Önerilen EQ-BE2 Kapsamı (P1 Bilimsel & Atlas Backend Geliştirmeleri)

EQ-BE1 ile tüm P0 kalıcılık ve kurtarma engelleri (EQ-4/5 tam kayıtlar, 4 EQ-8C testi, Sisam 184/186, 5 retrospektif holdout, 3 EQ-7R GMM senaryosu, kalıcı Docker volume) çözülmüştür. Önerilen **EQ-BE2** fazı, `EARTHQUAKE_BACKEND_ENHANCEMENT_BACKLOG.md` içindeki P1 backend yeteneklerini kapsar:

1. **Atlas Gelişmiş Sorgu ve Zaman Agregasyonu (`EARTHQUAKE_ATLAS_BACKEND_ENHANCEMENT_HANDOFF.md`):**
   - Bbox, sağlayıcı, derinlik ve büyüklük filtreli sayfalı katalog sorgusu + aynı filtreye ait kesin toplam (`total_filtered_count`).
   - UTC zaman dilimi agregasyonu (tam katalog histogramı, yarı-açık sınır testleri, sorgu bütçesi & EXPLAIN ANALYZE indeks doğrulaması).
2. **Sismisite & Kümelendirme P1 Uzantıları:**
   - Kalıcı **Tinti–Mulargia** ayrık $b$-değeri alanı ve çok pencereli **zamansal $M_c$** zaman serisi.
   - **Yaklaşık HDBSCAN** (`N > 2500`, `APPROXIMATE_SPARSE_KNN_MST`) kalıcı karşılaştırma çalışması.
   - Küme üye ve gürültü **geometrileri** (sayfalı, eksik geometriyi uydurmayan).
   - **İkinci fay null modeli** (`SPATIALLY_RESTRICTED_RANDOMIZATION` yanına ikinci bağımsız null model).
3. **Artçı Deprem P1 Uzantıları:**
   - Diziye bağlı sayfalı **artçı olay üyeliği** (`canonical_event_id`, UTC, büyüklük, geometri) ve **gözlenen artçı zaman serisi** (günlük histogram).
4. **Kaynak Köken Zinciri (Lineage):**
   - `snapshot → acquisition_run → source_revision → canonical_event` gerçek kayıtlı bağları.

---

## 2. EQ-BE2 Dışında Bırakılan Fazlar

- **EQ-BE3 (`NOT_STARTED`):** Sayısal ESHM20 PSHA tehlike eğrisi / raster edinimi (EFEHR TLS zinciri ve lisans doğrulaması dahil).
- **EQ-BE4 (`NOT_STARTED`):** P2 ürün kabiliyetleri (yoğunluk/vector tile, STAI/belirsizlik ayrıştırma).
- **EQ-9 (`NOT_STARTED`):** Çoklu tehlike platform entegrasyonu.
