# AFET360 — EQ-BE3 ESHM20 Sayısal Sismik Tehlike Edinimi Raporu

- **Tarih:** 4 Aralık 2026
- **Aktif Ajan:** Google Antigravity
- **Dal & PR:** `antigravity/earthquake-eq0-foundation` · [Draft PR #7](https://github.com/ErdemYy/AFET360/pull/7)
- **EQ-BE2 Kapanış Commit'i:** `c048eca` (`EQ-BE2: ACCEPTED / CLOSED`)
- **Nihai Faz Durumları:** EQ-BE2 **`ACCEPTED / CLOSED`** · EQ-BE3 **`REVIEW_REQUIRED`** · EQ-BE4 / EQ-9 / Codex Frontend Integration **`NOT_STARTED`** · Frontend **`PRESERVED`** (`apps/web/` `0` değişiklik) · Main merge `NOT_PERFORMED` · Public deployment `NOT_PERFORMED` · Otomatik toplama `DISABLED`

## 1. Özet Bulgular

1. **TLS Kök Nedeni & Resmî Çözüm:** `hazard.efehr.org` sunucusunun ara sertifikayı (`CN=YE2`) eksik göndermesi nedeniyle Python OpenSSL/certifi altında `BLOCKED_TLS_CHAIN` olduğu kanıtlandı (`verify=False` kullanılmadı). Resmî birleşik ETH Zürich REST servisi **`https://efehr-services.ethz.ch/hazard/api/v1`** (`TLSv1.3`, tam zincir, `CC-BY-4.0`, DOI `10.12686/a15` & `10.12686/eshm20-output`) strict TLS ile doğrulandı.
2. **Kontrollü Veri Edinimi:** Toplam **`1.625.824` bayt (~1,55 MiB)** / `1 GiB` aktarım bütçesi ile **`252`** doğrulanmış sayısal tehlike eğrisi (`12` referans konum → `14` yerli ESHM20 düğümü × `3` IMT [`PGA`, `SA[0.20s]`, `SA[1.00s]`] × `6` epistemik eğri: `mean` + `q05/q16/q50/q84/q95`) ve **`8`** yerli çözünürlüklü (`0.1°`, `EPSG:4326`) doğrulanmış COG raster (`PGA` ve `SA[0.20s]` × `475`/`2475` yıl × Ege + Muğla Offshore) edinildi.
3. **Kısmi Upstream Engel:** `SA[1.00s]` `/v1/maps/area` sorguları ETH Zürich sunucu zaman aşımı/HTTP 500 nedeniyle **`BLOCKED`** kaydedildi (`SA[1.00s]` sayısal eğrileri ise 12/12 konumda `VERIFIED_AVAILABLE`).
4. **Bilimsel Doğrulama:** 252/252 eğri monotonluk/birim/site-condition (`rock_vs30_800ms-1`, `Vs30=800 m/s`) testini geçti; `48/48` eğri–harita düğüm çapraz doğrulamasında medyan bağıl fark **`%1,45`** (min `%0,43`, maks `%5,66`).
5. **Migrasyon & API:** `eq_be3_eshm20_numerical_hazard` (`2` değişmez tablo, `4` tetikleyici; toplam `57` science tablosu, `33` deprem tablosu) ve **`5`** yeni salt-okunur GET ucu (toplam **`76`**) eklendi.
6. **Yerel Docker Notu:** Bu oturumda yerel Windows Docker Desktop daemon'ı çalışmadığı için canlı yerel PostGIS backup/restart ve yerel `127.0.0.1:18087` Earthquake Edge testleri yerelde **`NOT_RUN (LOCAL_DOCKER_DAEMON_STOPPED)`** olarak raporlanır; tam izole PostGIS 17-3.6 migrasyon, drift, idempotency, version-conflict ve API testleri GitHub Actions Linux CI (Review CI & Push CI) üzerinde doğrulanır.
