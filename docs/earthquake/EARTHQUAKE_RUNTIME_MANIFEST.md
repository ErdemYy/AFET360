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

EQ-7R ile eklenen [`scripts/earthquake_runtime.py`](../../scripts/earthquake_runtime.py) aracı Codex EQ-8 için tüm yaşam döngüsünü tek komutla yönetir (Windows `asyncio.SelectorEventLoop` dahil; Wildfire ortamına dokunmaz):

```powershell
$py = "C:\Users\Erdem\Documents\AFET360\.venv\Scripts\python.exe"
$rt = "C:\Users\Erdem\Documents\AFET360-Earthquake\scripts\earthquake_runtime.py"

& $py $rt start    # İzole PostGIS (127.0.0.1:55439) + roller + Alembic upgrade head
& $py $rt import   # 3 snapshot + 40.710 sağlayıcı revizyonu + 11.026 proximity + EQ-4/5/6 tam import
& $py $rt serve    # Salt-okunur FastAPI (afet360_app, 127.0.0.1:18087, SelectorEventLoop)
& $py $rt health   # /health/ready + /api/v1/earthquakes/capabilities doğrulaması
& $py $rt status   # Konteyner durumu ve snapshot kanonik sayıları
& $py $rt stop     # İzole konteyneri temiz kapatma
```

### 2.5 Manuel Temiz Kapatma

```powershell
docker rm -f afet360-eq-runtime-postgis afet360-eq7-postgis
```
