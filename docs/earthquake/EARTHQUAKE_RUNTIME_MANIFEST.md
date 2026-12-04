# AFET360 — Deprem İzole Çalışma Zamanı Manifesti (EQ-7)

- **Faz:** EQ-7 (Backend Entegrasyonu, Doğrulama, Performans ve Handoff)
- **Çalışma ağacı:** `C:\Users\Erdem\Documents\AFET360-Earthquake` (yalnızca izole earthquake worktree)
- **Dal:** `antigravity/earthquake-eq0-foundation`
- **Otomatik veri toplama:** `DISABLED` (`automatic_collection_enabled = false`)
- **Wildfire izolasyonu:** Ana `C:\Users\Erdem\Documents\AFET360` dizini, ana `.env`, ana Docker servis/volume'ları ve Wildfire PR `#6` değiştirilmez.

## 1. İzole Port ve Servis Topolojisi

| Bileşen | İzole Ad / Bağlantı | Rol / Politika | Not |
| --- | --- | --- | --- |
| İzole PostGIS | Konteyner `afet360-eq7-postgis`, `postgis/postgis:17-3.6` | `127.0.0.1:55439` | Yerel önbellekten başlatılır (`0 MiB` dış indirme), geçici test sonrası `--rm` ile kaldırılır |
| İzole Veritabanı | `afet360_eq7` (geri yükleme doğrulaması: `afet360_eq7_restored`) | Sahip: `afet360_owner` | PostGIS eklentisi `public` şemasında |
| FastAPI (Salt-Okunur API) | `http://127.0.0.1:18087` | DB rolü: `afet360_app` | `NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS NOINHERIT`; `science.*` üzerinde yalnızca `SELECT` |
| Operasyonel Worker Rolü | `afet360_ops_worker` | En az yetki (`NOINHERIT`) | Deprem bilimsel tablolarına yazma yetkisi yoktur; otomatik scheduler `DISABLED` |

## 2. Başlatma ve Durdurma Komutları

### 2.1 İzole PostGIS Başlatma ve Migrasyon

```powershell
docker run -d --rm --name afet360-eq7-postgis `
  -e POSTGRES_PASSWORD=<LOCAL_TEMP_PASS> `
  -p 127.0.0.1:55439:5432 `
  postgis/postgis:17-3.6
```

Roller (`afet360_owner`, `afet360_app`, `afet360_ops_worker` — `NOINHERIT` zorunlu) ve `afet360_eq7` oluşturulduktan sonra `alembic.command.upgrade(cfg, "head")` bağlantısı `cfg.attributes["connection"] = conn` ile çalıştırılır (`infrastructure/alembic/env.py` sözleşmesi).

### 2.2 Gerçek Arşiv İçe Aktarımı (İdempotent)

```powershell
$env:PYTHONPATH="C:\Users\Erdem\Documents\AFET360-Earthquake\apps\api"
C:\Users\Erdem\Documents\AFET360\.venv\Scripts\python.exe `
  C:\Users\Erdem\Documents\AFET360-Earthquake\scripts\import_earthquake_archives.py `
  --database-url "postgresql+psycopg://afet360_owner:<LOCAL_TEMP_PASS>@127.0.0.1:55439/afet360_eq7"
```

### 2.3 Windows Üzerinde Salt-Okunur FastAPI Başlatma

> **KRİTİK WINDOWS NOTU:** Python 3.12+ Windows ortamında `psycopg` async motoru `ProactorEventLoop` ile çalışmaz. Uvicorn mutlaka `asyncio.SelectorEventLoop` ile başlatılmalıdır:

```powershell
$env:PYTHONPATH="C:\Users\Erdem\Documents\AFET360-Earthquake\apps\api"
$env:AFET360_DATABASE_URL="postgresql+psycopg://afet360_app:<LOCAL_TEMP_PASS>@127.0.0.1:55439/afet360_eq7"
$env:AFET360_ENV="development"
C:\Users\Erdem\Documents\AFET360\.venv\Scripts\python.exe -c "import asyncio, sys, uvicorn; cfg = uvicorn.Config('afet360_api.main:create_app', factory=True, host='127.0.0.1', port=18087, log_level='info'); srv = uvicorn.Server(cfg); asyncio.run(srv.serve(), loop_factory=asyncio.SelectorEventLoop) if sys.platform == 'win32' else asyncio.run(srv.serve())"
```

Sağlık doğrulaması:
- `GET http://127.0.0.1:18087/health/ready` → `200 {"status":"AVAILABLE","postgres":"AVAILABLE","postgis":"AVAILABLE"}`
- `GET http://127.0.0.1:18087/api/v1/earthquakes/capabilities` → `200 OK`

### 2.4 Tek Komutlu Tekrar Üretilebilir Çalışma Zamanı (`scripts/earthquake_runtime.py`)

EQ-BE1 ile güncellenen [`scripts/earthquake_runtime.py`](../../scripts/earthquake_runtime.py) aracı kalıcı adlandırılmış Docker volume (`afet360_eq_runtime_pgdata`, `AutoRemove=false`) kullanır ve konteyner durdurulduğunda veritabanını silmez:

```powershell
$py = "<SHARED_VENV_PYTHON>"
$rt = "scripts/earthquake_runtime.py"

& $py $rt start                # Kalıcı volume (afet360_eq_runtime_pgdata) + PostGIS (127.0.0.1:55439) + Alembic upgrade head
& $py $rt import               # İdempotent tam bilimsel kurtarma (opsiyonel --export-bundle / --from-bundle)
& $py $rt serve                # Salt-okunur FastAPI (afet360_app, 127.0.0.1:18087, SelectorEventLoop)
& $py $rt health               # /health/ready + /api/v1/earthquakes/capabilities doğrulaması
& $py $rt status               # Konteyner, volume ve snapshot kanonik sayıları
& $py $rt verify-persistence   # 31 deprem tablosu satır sayısı + 14 SHA-256 içerik özeti
& $py $rt backup --output <p>  # pg_dump -Fc + SHA-256 yedekleme
& $py $rt restart              # Kontrollü yeniden başlatma (kalıcı volume korunur)
& $py $rt stop                 # Konteyneri durdurur (kalıcı volume SİLİNMEZ)
```

## 3. EQ-BE1, EQ-BE2 & EQ-BE3 Doğrulanmış Kalıcı Yetenek Envanteri (`afet360_eq_runtime`)

- **Alembic Head:** `eq_be3_eshm20_numerical_hazard` (33 deprem tablosu, 16 SHA-256 içerik özeti, 2 yeni Atlas bileşik indeksi, 2 yeni değişmez sayısal tehlike tablosu)
- **API Toplamı:** `76` salt-okunur `GET` ucu (`63` EQ-7 korunan + `8` EQ-BE2 + `5` EQ-BE3 yeni)
- **Kontrollü Restart Doğrulaması:** EQ-BE2 (`31/31` tablo, `14/14` SHA-256) doğrulandı; EQ-BE3 yerel canlı restart kontrolü bu oturumda Docker Desktop daemon kapalı olduğu için `NOT_RUN (LOCAL_DOCKER_DAEMON_STOPPED)`, izole PostGIS 17-3.6 migrasyon/kalıcılık/API doğrulaması GitHub Actions Linux CI üzerinde yürütülür.

| Bilimsel Yetenek | Kalıcı Sayı | Durum | Şema / Yöntem Sürümü | Kurtarma Modu | Hak / Kısıt | Bilinen Sınır |
| --- | ---: | --- | --- | --- | --- | --- |
| Tarihsel Kataloglar (3 snapshot) | `103.832` kanonik üyelik (`11.026` + `43.872` + `48.934`), `40.710` izinli revizyon | `AVAILABLE` | `eq_be2_advanced_backend` (`ix_eq_canonical_run_time_id`, `ix_eq_canonical_run_lat_lon`) | `EXACT_ARTIFACT_RECOVERY` | EMSC `CC-BY-4.0`, USGS `Public Domain`, ISC ham hariç (`91.785`), türev `LOCAL_RESEARCH_ONLY` | Toplam benzersiz fiziksel deprem sayısı değildir |
| Aktif Faylar & 2B Yakınlık | `215` GEM segmenti, `11.026` Ege yakınlık | `AVAILABLE` | `eq3_earthquake_active_faults` | `EXACT` + `REPRODUCIBLE_LOCAL_RECOMPUTATION` | GEM `CC-BY-SA-4.0` + ISC yerel | 2B yüzey izi, tektonik nedensellik değil |
| Sismisite, $M_c(t)$ & GR (EQ-4 + EQ-BE2) | `3` analiz çalışması, `12` $M_c$, `6` GR (`3` Aki–Utsu + `3` Tinti–Mulargia), `15` mekânsal hücre, **`30` zamansal $M_c(t)$ penceresi** | `AVAILABLE` | `eq_be2_advanced_backend` (`eq4.gutenberg_richter.tinti_mulargia.v1`) | `REPRODUCIBLE_LOCAL_RECOMPUTATION` | `LOCAL_RESEARCH_ONLY` / `PUBLIC_SERVING_FAIL_CLOSED_REQUIRED` | Ek alt-kohortlar `ARCHIVE_SUMMARY_ONLY` |
| Mekânsal Kümelendirme & Fay Null (EQ-5 + EQ-BE2) | **`4` çalışma** (`ST-DBSCAN`, `DBSCAN`, `Exact Prim HDBSCAN N=2000`, **`Approx Sparse KNN HDBSCAN 11.026`**), **`279` küme**, **`26.052` üyelik**, `1` kararlılık, `1` KDE, **`3` mekânsal çalışma** (Moran + 2 fay null: `RANDOM_ROTATION_TRANSLATION` ve **`HOMOGENEOUS_SPATIAL_POISSON`**) | `AVAILABLE` | `eq_be2_advanced_backend` (`APPROXIMATE_SPARSE_KNN_MST`, `ARI=0.9850`) | `REPRODUCIBLE_LOCAL_RECOMPUTATION` | `LOCAL_RESEARCH_ONLY` / `PUBLIC_SERVING_FAIL_CLOSED_REQUIRED` | `/clustering/runs` varsayılanı `include_approximate=false` (EQ-8C uyumu) |
| Artçı Diziler, Üyeler & Gözlenen Seri (EQ-6 + EQ-BE2) | `5` kohort (`4` fiziksel ana şok, `2020_Samos_Izmir_M3.5_R70km_v2` dahil), **`6.656` üye** (`3.898` uygun + `2.758` `BELOW_MC`), **`15` gözlenen seri** (`5/5 reconciled=true`), `2` declustering, `24` model kaydı | `AVAILABLE` | `eq_be2_advanced_backend` | `EXACT` + `REPRODUCIBLE_LOCAL_RECOMPUTATION` | `LOCAL_RESEARCH_ONLY` | Ana şok hariç; `HALF_OPEN_UTC_[start,end)` |
| Retrospektif Holdout (EQ-6/7R) | `5` değerlendirme (`[0.1, 30]` / `(30, 90]`) | `AVAILABLE` | `eq6.evaluation.chronological.v1` | `REPRODUCIBLE_LOCAL_RECOMPUTATION` | `LOCAL_RESEARCH_ONLY` | `as_of_eligible=false`, `fixed_origin_multistep_forecast=false` |
| GMM Senaryoları (EQ-7R) | `3` ASB14 senaryosu (`2` örnekleyici + `1` fail-closed) | `AVAILABLE` | `eq6.gmm.akkar_sandikkaya_bommer_2014_rjb.v1` | `REPRODUCIBLE_LOCAL_RECOMPUTATION` | `LOCAL_RESEARCH_ONLY` | Referans kaya `Vs30=800 m/s`, bina riski değildir |
| ESHM20 Metadata & Sayısal Tehlike (EQ-BE3) | `1` dataset (`10.12686/eshm20-main-datasets`), `2` PGA tanımı + **`252` doğrulanmış sayısal eğri** (`PGA`/`SA[0.20s]`/`SA[1.00s]`) + **`8` yerli `0.1°` COG** (`PGA`/`SA[0.20s]` × `475`/`2475` yıl × Ege & Muğla) | `PARTIAL_PRODUCT_COVERAGE` (`4/6` harita, `3/3` IMT eğri) | `eq_be3_eshm20_numerical_hazard` | `CONTROLLED_STRICT_TLS_ACQUISITION` | `OPEN_CC_BY_4_0` (`efehr-services.ethz.ch`, DOI `10.12686/a15`) | `SA[1.00s]` harita ETH Zürich 5xx `BLOCKED`; legacy `hazard.efehr.org` `BLOCKED_TLS_CHAIN` |
| Muğla Pilot 3B Arazi COG | `4` `raster_assets` (`DISPLAY_READY`) | `AVAILABLE` | `0010_terrain` | `EXACT_ARTIFACT_RECOVERY` | Copernicus DEM GLO-30 Public | Yalnız Muğla pilot kapsamı |
