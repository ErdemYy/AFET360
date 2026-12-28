# AFET360 Deprem Modülü — EQ-1 Kabul Matrisi

**Tarih:** 27 Kasım 2026 · **Durum:** `REVIEW_REQUIRED` · **Branch:** `antigravity/earthquake-eq0-foundation` · **PR:** https://github.com/ErdemYy/AFET360/pull/7

| # | Kabul Kriteri | Durum | Gerçek Kanıt |
| --- | --- | --- | --- |
| 1 | EQ-0 Gitleaks güvenlik engeli gerçek kanıtla çözüldü | **PASS** | `806e8286` `package_runner.py` satır 779 & 782 `bearer_token=earthdata_token` yanlış pozitif doğrulandı; `scripts/quality_security.py` commit-pinned doğrulama + `tests/api/test_security_gate.py` eklendi; Review CI `46025561711` **19/19 PASS**. |
| 2 | EQ-0 kapanış kapısı EQ-1 başlamadan sağlandı | **PASS** | `46025561711` SUCCESS alındıktan sonra EQ-1 geliştirmesine geçildi; [EQ_0_REVIEW_RESOLUTION.md](EQ_0_REVIEW_RESOLUTION.md) kaydedildi. |
| 3 | Wildfire acquisition izolasyonu korundu | **PASS** | Ana worktree (`AFET360`), `.venv`, `.env`, Docker volume, `.local/research/wildfire/`, `package_runner.py`, PR #6 ve ana `graphify-out/` hiç değiştirilmedi. |
| 4 | Mevcut USGS Phase 2D pilotu ve 5 API ucu korundu | **PASS** | `operational/earthquake*.py`, `0007_earthquake_catalog.py` ve `test_earthquake_catalog.py` bozulmadan korundu; geriye uyumluluk test edildi. |
| 5 | Onaylı araştırma AOI'leri sürümlü tanımlandı | **PASS** | `eq-aoi-aegean-v1` (`25.0–31.5°E, 35.0–40.5°N`) ve `eq-aoi-mugla-offshore-v1` (`26.5–30.2°E, 35.8–38.0°N`) `contracts.py` + `science.earthquake_research_aois` içinde `EPSG:4326` + `WGS84_GEODESIC` ile tanımlandı. |
| 6 | 25+ alanlı `EarthquakeProviderRecord` ve `CanonicalEarthquakeEvent` sözleşmeleri oluşturuldu | **PASS** | Eksik alanlar `None` kalır, magnitüd ölçekleri eşitlenmez, ham ve normalize alanlar ayrıdır; toplu canonical birleştirme yapılmaz (`canonical_event_id=None`). |
| 7 | USGS FDSN adaptörü ve lisans ayrımı uygulandı | **PASS** | `earthquake/usgs.py` sayfalı/mekânsal/zaman/büyüklük/detay sorguları ve `may_persist_usgs` (`net=us` kamu malı; 3. taraf katkıcılar ayrılır). |
| 8 | EMSC SeismicPortal FDSN adaptörü uygulandı | **PASS** | `earthquake/emsc.py` sağlayıcıya özgü ayrıştırıcı, `CC BY 4.0` atfı, eksik kalite alanları `None` korunur. |
| 9 | ISC FDSN QuakeML XML adaptörü ve fail-closed lisans kapısı uygulandı | **PASS** | `earthquake/isc.py` `format=xml` ile tercihli+alternatif orijinler, çoklu magnitüdler, `depthType` ve kalite alanlarını kayıpsız okur; `isc-cel` ve XXE/DTD fail-closed reddedilir. |
| 10 | AFAD, KOERI, MTA, EFEHR, GEM kapıları korundu | **PASS** | `PROVIDER_READINESS_CATALOG` ve `/api/v1/earthquakes/providers/readiness` içinde tüm engel durumları açıkça sunulur; düz HTTP veya TLS bypass yoktur. |
| 11 | Güvenli HTTP istemcisi uygulandı | **PASS** | `earthquake/client.py`: host/path allowlist, katı TLS (`CERT_REQUIRED`), genel IP kontrolü, boyut sınırı, timeout, 429/5xx sınırlı retry, yönlendirme reddi, SHA-256. |
| 12 | Eklemeli migration ve izolasyon doğrulandı | **PASS** | `eq1_earthquake_source_foundation` (`down_revision=0010_terrain_raster_foundation`), 3 immutable tablo (+6 trigger), ana DB'ye uygulanmadı; izole DB'de upgrade/downgrade/drift/restore CI ile doğrulanır. |
| 13 | Küçük gerçek çok kaynaklı pilot yürütüldü | **PASS** | 2017-07-20 Bodrum–Kos 95 dk penceresi: USGS 4 olay (3,3 KiB), EMSC 5 olay (2,8 KiB), ISC 11 olay (461 KiB); toplam 467 KiB (≪ 50 MiB), 0 geçersiz kayıt, %100 idempotent replay. |
| 14 | 6 salt okunur EQ-1 API ucu eklendi | **PASS** | `/providers/readiness`, `/aois`, `/provider-events`, `/provider-events/{p}/{id}`, `.../revisions`, `.../provenance`; analitik/tahmin ucu yok; `official_early_warning=false`. |
| 15 | Offline test paketi ve güvenlik regresyonu geçti | **PASS** | `tests/api/test_earthquake_eq1.py`, `test_earthquake_catalog.py`, `test_security_gate.py`, `ruff`, `mypy` PASS; CI gerçek ağ/sır olmadan çalışır. |
| 16 | Frontend freeze korundu | **PASS** | `apps/web/` 0 değişiklik; 2 referans PNG ve 63 QA ekran görüntüsü korundu. |
| 17 | Graphify izolasyonu ve scope/hash doğrulandı | **PASS** | Ana wildfire `graphify-out/` değiştirilmedi; earthquake worktree `.graphifyignore` kapsamı ve dosya hash'leri bağımsız doğrulandı. |
| 18 | Büyük tarihsel edinim / analiz / EQ-2 başlatılmadı | **PASS** | Otomatik scheduler `DISABLED`, EQ-2 `NOT_STARTED`. |
