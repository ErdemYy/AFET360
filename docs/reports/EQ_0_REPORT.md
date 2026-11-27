# AFET360 Deprem Modülü — EQ-0 Nihai Teslim Raporu

**Tarih:** 27 Kasım 2026  
**Aktif Geliştirme Ajanı:** Google Antigravity  
**Depo:** `https://github.com/ErdemYy/AFET360` (`PRIVATE`)  
**EQ-0 Durumu:** `REVIEW_REQUIRED` (EQ-1 `NOT_STARTED`)

---

## 1. İzole Worktree Konumu
- **Deprem Worktree:** `C:\Users\Erdem\Documents\AFET360-Earthquake`
- **Ana (Wildfire) Worktree (Dokunulmadı):** `C:\Users\Erdem\Documents\AFET360`

## 2. Branch ve Base Commit
- **Deprem Branch:** `antigravity/earthquake-eq0-foundation`
- **Base Commit (`main` / `origin/main`):** `01c7b99b243de47cac9e4471cf4b19e30781a492` (*Merge pull request #5 from ErdemYy/antigravity/phase-3c-terrain-frontend*)
- **Wildfire Branch (Dokunulmadı):** `antigravity/phase-4a-wildfire-historical-data` @ `806e8286e38c9b893eff4cf7ecbcef39458d754d` (PR #6 korunur)

## 3. Aktif Wildfire Acquisition Güvenliği Kanıtı
- `git -C C:\Users\Erdem\Documents\AFET360 status --short --branch` temiz çalışma ağacı doğruladı.
- Hiçbir Python süreci sonlandırılmadı, `.venv` güncellenmedi, Docker servis/volume'ları değiştirilmedi, `.env` ve `.local/research/wildfire/` arşivine dokunulmadı, ana `graphify-out/` yeniden yazılmadı.

## 4. Mevcut Deprem Altyapısı Denetimi
Kabul edilmiş `main` (`01c7b99`) üzerinde aşağıdakiler gerçek olarak mevcuttur ve korunacaktır ([EARTHQUAKE_ARCHITECTURE.md](../earthquake/EARTHQUAKE_ARCHITECTURE.md)):
- **USGS Phase 2D Pilotu:** `apps/api/afet360_api/operational/earthquake.py`, `earthquake_storage.py`, `earthquake_routes.py`, `scripts/earthquake_pilot.py`, migration `0007_earthquake_catalog.py` (1 USGS olayı, 1 revizyon, immutable tablolar, 5 salt okunur `/api/v1/earthquakes/*` ucu, `tests/api/test_earthquake_catalog.py`).
- **AFAD Probu ve Ayrıştırıcı:** `probe_targets.py` (katı TLS ile `servisnet.afad.gov.tr` HTTP 200) ve sentetik ayrıştırma testi; kalıcı saklama ve API sunumu `BLOCKED_RIGHTS_UNKNOWN` ile kapalı.
- **Ortak Çekirdek:** `SourceDataset`, `SourceRevision`, `ProvenanceRecord`, `HazardEvent`, `EventCluster`, `SpatialCoverage`, `RiskAssessment`, `OfficialAlert`, `ResearchAdvisory` ve PostGIS `SRID 4326`/`EPSG:32635` sorguları.
- **MapLibre `usgs` Katmanı:** `apps/web/app/workspace/` altında mevcuttur ve **EQ-0–EQ-7 boyunca dondurulmuştur** (`apps/web/` 0 değişiklik).

## 5. İncelenen Bilimsel Kaynak Sayısı
- **47 hakemli/teknik bilimsel yayın** + **9 resmî kurumsal standart/portal** = **56 nitelikli kaynak** ([EARTHQUAKE_LITERATURE_REVIEW.md](../earthquake/EARTHQUAKE_LITERATURE_REVIEW.md)).

## 6. Doğrulanan DOI Sayısı
- **44/44 DOI**, `https://doi.org/api/handles/` üzerinden `responseCode=1` ile programatik olarak doğrulandı (**0 başarısız**). Kalan 3 klasik referans (Aki 1965, Utsu 1965, Marzocchi & Sandri 2003) DOI öncesi / DOI'siz kanonik literatür olarak etiketlendi.

## 7. Veri Sağlayıcı Sonuçları
7 birincil sağlayıcı (USGS, AFAD, Kandilli/KOERI, EMSC, ISC, MTA, GEM) + EFEHR, 14 kriterli karşılaştırma matrisinde belgelendi ([EARTHQUAKE_SOURCE_MATRIX.md](../earthquake/EARTHQUAKE_SOURCE_MATRIX.md)). Doğrulanmayan metrikler `UNKNOWN` olarak işaretlendi.

## 8. Gerçek Erişim Pilotları (Katı TLS Doğrulaması ile)
27 Kasım 2026'da `ssl.create_default_context()` ile yürütülen 12 küçük probun sonuçları:
- **USGS FDSN Event API (`v2.8.4`):** HTTP 200, TLS OK, 1.159 bayt (562 ms) — `us20009ynd` ($M_{ww}$ 6.6).
- **AFAD `servisnet` Event API v2:** HTTP 200, TLS OK, 2 bayt (`[]`, 187 ms); `deprem.afad.gov.tr/event-service` HTTP 200 (188 ms); `tdth.afad.gov.tr` HEAD `RemoteDisconnected` (359 ms).
- **EMSC SeismicPortal FDSN:** HTTP 200, TLS OK, 624 bayt (344 ms) — `20170720_0000091` ($M_w$ 6.6).
- **ISC FDSN Event API:** HTTP 200, TLS OK, 2.048 bayt (844 ms) — `610790782` (ISC/GCMT $M_W$ 6.64).
- **GEM GAF-DB GitHub API:** HTTP 200, TLS OK, 19.119 bayt (625 ms) — SPDX `CC-BY-SA-4.0`.
- **MTA Diri Fay Portalı:** HTTP 200, TLS OK (250 ms).
- **KOERI (`lst0.asp`):** Düz HTTP 200 (94 ms); **HTTPS 45s timeout** (güvenlik modeli gereği düz HTTP alınmaz).
- **EFEHR (`hazard.efehr.org`):** **`SSL: CERTIFICATE_VERIFY_FAILED`** (`unable to get local issuer certificate`, 422 ms) — TLS kapatılmaz.

## 9. Kaynak Lisansları ve Erişim Engelleri
- **Açık Lisanslı (Doğrudan EQ-1–EQ-3 Adayı):** USGS (`net=us` kamu malı), EMSC (`CC BY 4.0`), ISC / ISC-GEM (akademik atıf / `CC BY-SA 3.0`), GEM GAF-DB (`CC-BY-SA-4.0`).
- **Erişim/Lisans Engeli Açık Kalanlar:** AFAD (`BLOCKED_RIGHTS_UNKNOWN` kalıcı saklama/dağıtım), MTA (`All Rights Reserved` yeniden dağıtım kısıtı), KOERI (HTTPS timeout + açık API/CC lisansı yok), EFEHR (TLS zincir hatası; DOI arşivi alternatif).

## 10. Önerilen Coğrafi Kapsam
- Mevcut **Muğla Wildfire AOI v1** değiştirilmez.
- Deprem modülü için birincil kapsam olarak **Seçenek B: Ege Bölgesi ve Doğu Ege Denizi (`eq-aoi-aegean-v1`, `25.0–31.5°E, 35.0–40.5°N`)** ve iç içe odak alt-bölgesi olarak **Muğla + Yakın Açık Deniz (`eq-aoi-mugla-offshore-v1`)** önerilir ([EARTHQUAKE_RESEARCH_PROTOCOL.md](../earthquake/EARTHQUAKE_RESEARCH_PROTOCOL.md)).

## 11. Önerilen Tarihsel Araştırma Dönemi
- Birincil analiz ve modelleme penceresi: **2000–günümüz** (yüksek yoğunluklu alt pencere: **2010–günümüz**).
- Uzun dönem büyük deprem ($M \ge 5.0$) tektonik bağlamı: **1970–günümüz** (ISC-GEM ile 1900+ opsiyonel).

## 12. Bilimsel Analiz Yöntemleri
Temel sismoloji, Gutenberg–Richter (Aki–Utsu MLE + bootstrap CI), katalog tamlığı ($M_c$: MAXC/GFT/MBS, zamansal ve mekânsal $M_c(x,t)$), declustering (Gardner–Knopoff, Reasenberg, Zaliapin–Ben-Zion), Modified Omori–Utsu, Båth yasası, ETAS (olasılıksal), DBSCAN/HDBSCAN/ST-DBSCAN/KDE/fay yakınlığı ve PSHA/GMM (Akkar vd. 2014, TDTH, ESHM20) yöntemleri bilimsel sınırlarıyla değerlendirildi.

## 13. Deprem Veri Sözleşmeleri
25 alanlı `EarthquakeProviderRecord`, ayrı `CanonicalEarthquakeEvent`, magnitüd ölçeği eşitleme yasağı, `depth_km=null`/`depth_fixed` kuralları ve belirsizlik kuyruklu çok kaynaklı uzlaştırma stratejisi tanımlandı ([EARTHQUAKE_DATA_CONTRACTS.md](../earthquake/EARTHQUAKE_DATA_CONTRACTS.md)).

## 14. Backend Mimarisi
Mevcut FastAPI + PostgreSQL/PostGIS + Leased Worker modüler monoliti üzerinde 10 domain paketi (`acquisition..evaluation`), 4 aday append-only migration (`0011..0014`, EQ-0'da uygulanmadı) ve 10 aday salt okunur API ucu tasarlandı ([EARTHQUAKE_ARCHITECTURE.md](../earthquake/EARTHQUAKE_ARCHITECTURE.md)).

## 15. Profesyonel Sistem Karşılaştırması
11 profesyonel/bilimsel deprem sistemi (USGS Latest, USGS Hazards, AFAD, AFAD TDTH, KOERI, EMSC, IRIS/EarthScope, ISC, GEM OpenQuake, ShakeAlert, EFEHR/ESHM20) 10 kriterle karşılaştırıldı ([EARTHQUAKE_PROFESSIONAL_SYSTEMS_REVIEW.md](../earthquake/EARTHQUAKE_PROFESSIONAL_SYSTEMS_REVIEW.md)).

## 16. EQ-1–EQ-9 Yol Haritası
Tüm fazlar kapsam, çıktı, bağımlılık, veri, kabul kriteri, bilimsel sınır, test ve kaynak bütçesiyle [EARTHQUAKE_ROADMAP.md](../earthquake/EARTHQUAKE_ROADMAP.md) içinde planlandı.

## 17. Donanım ve Ağ Kullanımı
- **Dış ağ transferi:** 33.668 bayt (**~32,9 KiB** / 50 MiB bütçe — <%0,07).
- **İzole worktree disk kullanımı:** 3.029.546 bayt (**~2,89 MiB**).
- **Docker / CPU / GPU:** Yeni Docker container başlatılmadı, CPU/GPU yoğun iş çalıştırılmadı.

## 18. Graphify Sonuçları
- Mimari denetim ana `graphify-out/graph.json` üzerinde salt okunur sorguyla başlatıldı (`2.213` düğüm; deprem modülleri doğrulandı) ve gerçek kaynak kodundan teyit edildi.
- Ana worktree `graphify-out/` hiç değiştirilmedi; izole worktree `.graphifyignore` dosyasına yalnız `docs/earthquake/*.md` allowlist girdisi eklendi (`/.local/`, `/.env*`, `/graphify-out/`, `/docs/reports/` hariç).

## 19. Kabul Matrisi
30/30 kriterin ayrıntılı kanıt tablosu [EQ_0_ACCEPTANCE_MATRIX.md](EQ_0_ACCEPTANCE_MATRIX.md) dosyasındadır.

## 20–21. Review Commit, Draft PR ve Review CI
Push ve Draft PR açılışı sonrası üretilen gerçek commit SHA, Draft PR bağlantısı ve GitHub Actions Review CI koşu sonucu nihai teslim özetinde raporlanır.

## 22. Kalan Bilimsel ve Teknik Riskler
11 deprem modülü riski (`EQ-R01`–`EQ-R11`) [EARTHQUAKE_RISK_REGISTER.md](../earthquake/EARTHQUAKE_RISK_REGISTER.md) içinde kayıtlıdır (başlıca: AFAD/MTA lisans kapıları, KOERI HTTPS engeli, EFEHR TLS zinciri, $M_c$ heterojenliği/STAI, magnitüd ölçek farkı ve yanlış yorumlama riski).

## 23. Kullanıcı Kararı Gereken Konular
1. **Araştırma Bölgesi (AOI):** Önerilen Seçenek B (`eq-aoi-aegean-v1` + Muğla offshore odak) onayı.
2. **Tarihsel Dönem:** Önerilen `2000–günümüz` (+ `1970–günümüz` $M \ge 5$) onayı.
3. **Lisans Stratejisi:** EQ-1–EQ-3'e açık lisanslı USGS + EMSC + ISC + GEM GAF-DB ile başlanması; AFAD ve MTA için ayrı izin/yerel kullanım kararı.
4. **Aday Deprem Hipotezleri (`EQ-H1`–`EQ-H5`):** Ana yangın tezinden ayrı olarak onaylanması.
5. **EQ-0 Kabulü ve EQ-1 Başlangıç İzni:** EQ-0 `ACCEPTED` kaydı ve EQ-1 için açık başlangıç onayı.
