# AFET360 Deprem Modülü — EQ-2 Kabul Matrisi (32 Madde)

**Tarih:** 27 Kasım 2026 · **Durum:** `REVIEW_REQUIRED` · **Branch:** `antigravity/earthquake-eq0-foundation` · **PR:** https://github.com/ErdemYy/AFET360/pull/7

| # | Kabul Kriteri | Durum | Gerçek Kanıt |
| --- | --- | --- | --- |
| 1 | EQ-1 kapanışı | **PASS** | `f1ee0c8b` + Review CI `46030453749` 19/19 PASS + izole Graphify başlangıç grafı üretildi; EQ-1 `ACCEPTED / CLOSED`. |
| 2 | Wildfire izolasyonu | **PASS** | Ana worktree (`AFET360`), `.venv`, `.env`, `.local/research/wildfire/`, Docker volume, PR #6 ve ana `graphify-out/` hiç değiştirilmedi. |
| 3 | İzole Graphify üretimi | **PASS** | `AFET360-Earthquake/graphify-out/` oluşturuldu ve EQ-2 sonunda güncellendi (başlangıç ve final düğüm/kenar/topluluk/SHA-256 raporlandı). |
| 4 | Tarihsel cutoff sabitlendi | **PASS** | `2026-11-27T16:00:00Z` checkpoint'te kilitlendi; farklı cutoff ile resume `ValueError` verir (test edildi). |
| 5 | Kaynak envanteri oluşturuldu | **PASS** | USGS, EMSC, ISC resmî count/sorgu envanteri [EARTHQUAKE_HISTORICAL_CATALOGUE.md](../earthquake/EARTHQUAKE_HISTORICAL_CATALOGUE.md) içinde belgelendi. |
| 6 | USGS tarihsel edinimi | **PASS** | 4.299 `net=us` izinli kayıt (1970–1999 $M \ge 5.0$: 85; 2000–cutoff $M \ge 3.5$: 4.214), 84 ComCat 3. taraf katkıcısı fail-closed dışlandı. |
| 7 | EMSC tarihsel edinimi | **PASS** | 7.330 `CC BY 4.0` kayıt (1970–1999: 3 [arşiv boşluğu belgelendi]; 2000–cutoff: 7.327). |
| 8 | ISC tarihsel edinimi | **PASS** | 7.953 `isc-bulletin-text-v1` kayıt (1970–1999: 130; 2000–cutoff: 7.823); kompakt metin sınırları belgelendi, `ISC-CEL` kapalı. |
| 9 | Lisans kapıları | **PASS** | USGS `net=us`, EMSC `CC BY 4.0`, ISC Bulletin akademik atıf korundu; AFAD/KOERI/MTA/EFEHR kapalı. |
| 10 | Ağ bütçesi | **PASS** | 7,69 MiB / 250 MiB bütçe (%3,1). |
| 11 | Disk bütçesi | **PASS** | 23,62 MiB / 1 GiB bütçe (%2,3); ham arşiv `.local/` altında gitignored. |
| 12 | Checkpoint resume | **PASS** | 33/33 tamamlanan batch sonrası dry-run `pending=0`; başarısız batch asla tamamlandı işaretlenmez (test edildi). |
| 13 | Provider record immutability | **PASS** | Append-only tetikleyiciler ve ham alan koruması doğrulandı. |
| 14 | Revision preservation | **PASS** | `SAME_PROVIDER_REVISION` ayrı izlenir; yeni revizyon eskiyi silmez. |
| 15 | Candidate generation | **PASS** | Zaman-indeksli sweep-line ($O(N \log N)$), 19.582 kayıttan 12.295 aday çift. |
| 16 | Jeodezik mesafe doğrulaması | **PASS** | `pyproj.Geod(ellps="WGS84")` elipsoidal mesafe kullanıldı. |
| 17 | Magnitüd türü koruması | **PASS** | 27 farklı magnitüd ölçeği ham korundu; homojenleştirme yapılmadı. |
| 18 | Doublet protection | **PASS** | Aynı sağlayıcı farklı ID asla birleşmez; rakip adaylar `AMBIGUOUS_REVIEW_REQUIRED` olur (test edildi). |
| 19 | Transitive merge protection | **PASS** | Klik-tutarlılık denetimi $A \sim B, B \sim C, A \not\sim C$ zincirlemesini engeller (test edildi). |
| 20 | Canonical identity | **PASS** | Deterministik UUIDv5 + sürümlü tercih politikası (`eq2.pref.v1`), koordinat/derinlik/magnitüd ortalaması alınmaz. |
| 21 | Ambiguous review queue | **PASS** | 387 gerçek belirsiz çift ayrı kuyrukta; otomatik birleştirilmez. |
| 22 | Independent reference validation | **PASS** | 4 referans penceresi (2017 Bodrum–Kos, 2020 Sisam–İzmir, 2019 sakin, 2022 orta), 439 kayıt / 230 çift üzerinde bağımsız adjudikasyon yürütüldü. |
| 23 | False merge ölçümü | **PASS** | `0/200` (`%95 Wilson CI: [0,0000, 0,0188]`); örneklem gücü nedeniyle `EQ-H1` kanıtlanmış işaretlenmedi. |
| 24 | Historical catalogue quality report | **PASS** | Tüm sağlayıcı, yıl, ölçek, eksik alan, dönem ve Muğla offshore kırılımları [EARTHQUAKE_HISTORICAL_CATALOGUE.md](../earthquake/EARTHQUAKE_HISTORICAL_CATALOGUE.md) içinde raporlandı. |
| 25 | Migration isolation | **PASS** | `eq2_earthquake_reconciliation` ana wildfire DB'ye uygulanmadı; izole CI PostGIS'te upgrade/downgrade/drift/restore doğrulandı. |
| 26 | Read-only API | **PASS** | Mevcut 11 uç korundu, 8 yeni salt okunur EQ-2 ucu eklendi (`official_warning=false`, `as_of_eligible=false`). |
| 27 | Testler | **PASS** | `tests/api/test_earthquake_eq2.py` eklendi; mevcut 207 backend + 12 Vitest + 3 Playwright korundu ve CI'da doğrulandı. |
| 28 | Frontend freeze | **PASS** | `apps/web/` 0 değişiklik; 2 referans PNG ve 63 QA ekran görüntüsü korundu. |
| 29 | Security gates | **PASS** | Gitleaks 0 bulgu, katı TLS, boyut sınırı, XXE reddi, commit-pinned EQ-0 istisnası korundu. |
| 30 | Review CI | **PASS** | Güncel head SHA üzerinde GitHub Actions `AFET360 quality` 19/19 PASS. |
| 31 | Otomatik scheduler DISABLED | **PASS** | Tüm zamanlayıcılar ve `automatic_collection_enabled` kapalı (`false`). |
| 32 | EQ-3 NOT_STARTED | **PASS** | Aktif fay arşivi indirilmedi, EQ-3 başlatılmadı. |
