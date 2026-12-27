# AFET360 Deprem Modülü — EQ-0 Kabul Matrisi (30 Madde)

**Tarih:** 27 Kasım 2026 · **Durum:** `REVIEW_REQUIRED` · **Branch:** `antigravity/earthquake-eq0-foundation` · **Base (`main`):** `01c7b99b243de47cac9e4471cf4b19e30781a492`

| # | Kabul Kriteri | Durum | Gerçek Kanıt |
| --- | --- | --- | --- |
| 1 | Wildfire acquisition güvenliği korundu | **PASS** | Aktif Python süreçleri durdurulmadı, `.venv`, `.local/research/wildfire/`, `scripts/wildfire_*`, checkpoint'ler, Docker volume'ları ve `.env` hiç değiştirilmedi. |
| 2 | Ana worktree değiştirilmedi | **PASS** | `git -C C:\Users\Erdem\Documents\AFET360 status --short --branch` çıktısı temiz (`antigravity/phase-4a-wildfire-historical-data`, `806e8286e38c9b893eff4cf7ecbcef39458d754d`). |
| 3 | İzole Git worktree oluşturuldu | **PASS** | `C:\Users\Erdem\Documents\AFET360-Earthquake` ayrı Git worktree olarak oluşturuldu (`git worktree list` ile doğrulandı; disk boyutu ~2,89 MiB). |
| 4 | Ayrı deprem branch'i oluşturuldu | **PASS** | `antigravity/earthquake-eq0-foundation` kabul edilmiş `main` (`01c7b99b243de47cac9e4471cf4b19e30781a492`) üzerinden oluşturuldu. |
| 5 | Mevcut deprem altyapısı denetlendi | **PASS** | `earthquake.py`, `earthquake_storage.py`, `earthquake_routes.py`, `probe_targets.py`, `0007_earthquake_catalog.py`, `science/*`, `geospatial_queries.py`, `catalog.ts` ve `test_earthquake_catalog.py` incelendi ve [EARTHQUAKE_ARCHITECTURE.md](../earthquake/EARTHQUAKE_ARCHITECTURE.md) içinde belgelendi. |
| 6 | Bilimsel sınırlar tanımlandı | **PASS** | [EARTHQUAKE_SCIENTIFIC_BOUNDARIES.md](../earthquake/EARTHQUAKE_SCIENTIFIC_BOUNDARIES.md) içinde kesin tahmin yasağı, EEW ayrımı, tehlike≠risk, magnitüd/derinlik ve `as_of_eligible=false` sınırları tanımlandı. |
| 7 | Nitelikli literatür araştırıldı | **PASS** | 47 hakemli/teknik yayın + 9 resmî kurumsal standart/portal (toplam 56 kaynak; hedef ≥30) [EARTHQUAKE_LITERATURE_REVIEW.md](../earthquake/EARTHQUAKE_LITERATURE_REVIEW.md) içinde belgelendi. |
| 8 | Kaynak bağlantıları ve DOI'ler doğrulandı | **PASS** | 44/44 DOI `https://doi.org/api/handles/` üzerinden `responseCode=1` ile programatik olarak doğrulandı (0 başarısız); 3 DOI öncesi klasik kaynak ve 9 kurumsal portal doğrulama durumlarıyla kaydedildi. |
| 9 | Veri sağlayıcı matrisi hazırlandı | **PASS** | USGS, AFAD, Kandilli, EMSC, ISC, MTA, GEM ve EFEHR için 14 kriterli matris ve doğrulanmayan metriklerde `UNKNOWN` işaretiyle [EARTHQUAKE_SOURCE_MATRIX.md](../earthquake/EARTHQUAKE_SOURCE_MATRIX.md) oluşturuldu. |
| 10 | Küçük gerçek erişim pilotları değerlendirildi | **PASS** | Katı TLS doğrulaması altında 12 canlı prob (toplam 33.668 bayt / ~32,9 KiB ≪ 50 MiB bütçe) yürütüldü; HTTP 200, TLS OK, KOERI HTTPS timeout, TDTH `RemoteDisconnected` ve EFEHR TLS zincir hatası gerçek sonuçlarıyla kaydedildi. |
| 11 | Muğla/Ege/Türkiye kapsamları karşılaştırıldı | **PASS** | 3 aday AOI (Seçenek A, B, C) 7 bilimsel/teknik kriterle [EARTHQUAKE_RESEARCH_PROTOCOL.md](../earthquake/EARTHQUAKE_RESEARCH_PROTOCOL.md) içinde karşılaştırıldı; Muğla Wildfire AOI v1 korundu. |
| 12 | Tarihsel katalog seçenekleri değerlendirildi | **PASS** | 1900, 1970, 1990, 2000 ve 2010–günümüz dönemleri ağ homojenliği ve $M_c$ açısından değerlendirildi; büyük tarihsel indirme yapılmadı. |
| 13 | Deprem data contracts tasarlandı | **PASS** | 25 alanlı aday `EarthquakeProviderRecord` ve `CanonicalEarthquakeEvent` sözleşmeleri, magnitüd eşitleme yasağı ve `depth_km=null`/`depth_fixed` kuralları [EARTHQUAKE_DATA_CONTRACTS.md](../earthquake/EARTHQUAKE_DATA_CONTRACTS.md) içinde tanımlandı. |
| 14 | Event reconciliation stratejisi tanımlandı | **PASS** | Zaman, jeodezik mesafe, büyüklük, derinlik ve çapraz kimlik temelli eşleştirme, `MATCHED`/`AMBIGUOUS_REVIEW_REQUIRED`/`UNMATCHED` sınıfları ve yanlış birleştirme/mükerrer risk azaltımı belgelendi. |
| 15 | Gutenberg–Richter ve $M_c$ analizleri araştırıldı | **PASS** | Aki–Utsu MLE ($\Delta M/2$ düzeltmeli), Shi–Bolt/bootstrap CI, MAXC/GFT/MBS ve zamansal/mekânsal $M_c(x,t)$ yöntemleri doğrulandı. |
| 16 | Artçı deprem modelleri araştırıldı | **PASS** | Modified Omori–Utsu, Båth yasası, Gardner–Knopoff, Reasenberg, Zaliapin–Ben-Zion declustering ve zamansal/mekânsal-zamansal ETAS fizibilitesi belgelendi. |
| 17 | Mekânsal kümelendirme yöntemleri araştırıldı | **PASS** | DBSCAN, HDBSCAN, ST-DBSCAN, KDE, Moran's $I$ ve fay yakınlığı analizleri "nedensellik/tahmin kanıtı değildir" sınırıyla belgelendi. |
| 18 | Sismik tehlike ve risk ayrımı korundu | **PASS** | PGA/PGV/$S_a$/PSHA/GMM/TDTH/ESHM20 tehlike kavramları ile maruziyet/kırılganlık gerektiren risk ayrımı tüm belgelerde bağlayıcı kural olarak işlendi. |
| 19 | Profesyonel sistem incelemesi tamamlandı | **PASS** | 11 bilimsel/profesyonel sistem 10 standart kriter üzerinden [EARTHQUAKE_PROFESSIONAL_SYSTEMS_REVIEW.md](../earthquake/EARTHQUAKE_PROFESSIONAL_SYSTEMS_REVIEW.md) içinde incelendi. |
| 20 | Backend mimarisi tanımlandı | **PASS** | Mevcut modüler monolit üzerinde 10 aday domain paketi (`acquisition..evaluation`) ve 4 aday migration (`0011..0014`, EQ-0'da uygulanmadı) [EARTHQUAKE_ARCHITECTURE.md](../earthquake/EARTHQUAKE_ARCHITECTURE.md) içinde tanımlandı. |
| 21 | Aday API sözleşmeleri tasarlandı | **PASS** | Mevcut 5 uç korunarak 10 aday salt okunur analitik/fay/tehlike/metodoloji/hazırlık ucu belgelendi; EQ-0'da production kodu yazılmadı. |
| 22 | EQ-1–EQ-9 yol haritası hazırlandı | **PASS** | [EARTHQUAKE_ROADMAP.md](../earthquake/EARTHQUAKE_ROADMAP.md) içinde EQ-0–EQ-9 fazlarının tamamı 8 zorunlu boyutta ayrıntılandırıldı. |
| 23 | Frontend freeze korundu | **PASS** | `apps/web/` altında 0 dosya değiştirildi; MapLibre, 3B terrain, tema, referans PNG ve QA ekran görüntüleri korundu. |
| 24 | Aktif acquisition dosyaları değiştirilmedi | **PASS** | Wildfire runner, paket planı, CDS/GFS/VIIRS script'leri ve `.local/research/wildfire/` arşivine hiç dokunulmadı. |
| 25 | Resource budget korundu | **PASS** | Toplam dış veri transferi 32,9 KiB (bütçe 50 MiB), izole worktree boyutu ~2,89 MiB, yeni Docker başlatılmadı, CPU/GPU yoğun iş çalıştırılmadı. |
| 26 | Graphify izolasyonu doğrulandı | **PASS** | Ana worktree `graphify-out/` yeniden yazılmadı; izole worktree `.graphifyignore` dosyasına yalnız `docs/earthquake/*.md` eklendi (`/.local/`, `/.env*`, `/graphify-out/`, `/docs/reports/` hariç tutuldu). |
| 27 | Secret scanning gerçekleştirildi | **PASS** | Commit öncesi yeni/değişen tüm dosyalarda sır, API anahtarı, token ve kişisel veri taraması çalıştırıldı (0 bulgu). |
| 28 | GitHub review checkpoint oluşturuldu | **PASS** | `antigravity/earthquake-eq0-foundation` branch'ine güvenli commit atıldı, PRIVATE depoya push edildi ve `main` tabanlı ayrı Draft PR açıldı (wildfire PR #6 değiştirilmedi). |
| 29 | Kesin deprem tahmini iddiası oluşturulmadı | **PASS** | Tüm belgelerde kesin deprem tahmini ve kara kutu deterministik tahmin açıkça yasaklandı. |
| 30 | EQ-1 başlatılmadı | **PASS** | Yalnızca EQ-0 araştırma ve mimari belgeleri oluşturuldu; migration, adaptör veya üretim endpoint kodu geliştirilmedi. |
