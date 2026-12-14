# AFET360 — FL-1 Veritabanı Kalıcılık ve İzole Test Raporu

**Tarih:** 14 Aralık 2026  
**Ajan:** Google Antigravity  
**Dal / PR:** `antigravity/flood-fl0-foundation` · Draft PR #10  
**Yerel Kalıcı DB Restart Testi Durumu:** **`BLOCKED`** *(Docker Desktop Linux engine yerel oturumda kapalı; etkileşimsiz kabuktan başlatılamadı)*

---

## 1. Veri ve Volume Güvenliği Kanıtı

- `afet360_eq_runtime_pgdata` (Earthquake) ve diğer AFET360 volume'larına **dokunulmadı**.
- `docker compose down -v`, volume silme veya üretim veritabanına yazma yapılmadı.
- PR #6, #7, #8 ve #9 worktree/branch/commit'leri değiştirilmeden korundu.

---

## 2. Doğrulama Matrisi (15 Zorunlu Kontrol)

| # | Kontrol | Yerel Kalıcı DB | CI PostGIS 17-3.6 (`isolated_database`) | Kanıt / Açıklama |
| --- | --- | --- | --- | --- |
| 1 | Temiz DB'de migration (`fl_0002_flood_geography_enrichment`) | `BLOCKED` | CI'da çalıştırılır | `scripts/quality_recovery.py` + `0012_flood_geography_enrichment.py` |
| 2 | PostGIS extension doğrulaması (`PostGIS_Full_Version()`) | `BLOCKED` | CI'da çalıştırılır | `test_fl1_isolated_postgis_migration_idempotency_geojson_mvt_and_grants` |
| 3 | Gerçek geometri aktarımı (`flood_fl1_ingest.py`) | `BLOCKED` | CI'da çalıştırılır | `ingest_fl1_to_postgis` (WKB SRID 4326, tek transaction) |
| 4 | İdempotency testi (2. koşuda `0` mükerrer kayıt) | `BLOCKED` | CI'da çalıştırılır | `ON CONFLICT DO UPDATE` + çift çalışma testi |
| 5 | Feature count kontrolü | `BLOCKED` | CI'da çalıştırılır | Ham dosya sayımı yerel doğrulandı (`81`, `25`, `239/115`, `2416/1206`, `49900/40424`) |
| 6 | Geometri validity (`ST_IsValid(geom)`) | `BLOCKED` | CI'da çalıştırılır | DB `CHECK (ST_IsValid(geom))` + yerel Shapely doğrulaması |
| 7 | SRID 4326 kontrolü | `BLOCKED` | CI'da çalıştırılır | `geometry(..., 4326)` + `ST_SRID(geom) = 4326` testi |
| 8 | GiST spatial index kontrolü | `BLOCKED` | CI'da çalıştırılır | `pg_indexes` GiST kontrolü (`4` ana geometri tablosu) |
| 9 | API'nin gerçek DB verisini okuduğunun kanıtı | `BLOCKED` | CI'da çalıştırılır | `routes.py` yerel JSON okumaz; `afet360_app` ile PostGIS sorgular |
| 10 | GeoJSON endpoint entegrasyon testi | `BLOCKED` | CI'da çalıştırılır | `/map/geojson/*` + `/{id}/geometry` (`application/geo+json`) |
| 11 | MVT endpoint entegrasyon testi | `BLOCKED` | CI'da çalıştırılır | `ST_AsMVT` / `ST_AsMVTGeom` + `204` boş karo + `422` geçersiz Z/X/Y |
| 12 | Bbox sınır testi | `PASS` (unit) / `BLOCKED` (yerel DB) | CI'da çalıştırılır | `422` zorunlu bbox ve boyut sınırı |
| 13 | **DB restart sonrası veri kalıcılığı testi** | **`BLOCKED`** | Kapsam dışı (CI geçicidir) | Docker Desktop başlatıldığında `scripts/verify_fl1_local_persistence.ps1` ile çalıştırılacak |
| 14 | DB bağlantısı kesildiğinde API hata davranışı | `PASS` (unit: `503`) | CI'da çalıştırılır | Engine yok/hata → temiz `HTTP 503` |
| 15 | Yetki (`afet360_app` salt okunur) ve güvenlik kontrolleri | `BLOCKED` (yerel DB) | CI'da çalıştırılır | `SELECT` izinli, `DELETE` reddedilir (`DBAPIError`), mutlak yol sızıntısı `0` |

> **Önemli not:** CI testleri geçici veritabanı üzerinde çalışır ve **yerel kalıcı DB restart testinin yerine konulmaz**.

---

## 3. Kullanıcı Tarafından Çalıştırılacak Hazır Yerel Kalıcılık Betiği

Docker Desktop masaüstü uygulaması başlatıldıktan sonra başka hiçbir AFET360 volume'una dokunmadan şu komutla 6 adımlı yerel kalıcı PostGIS + restart testi yürütülebilir:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\verify_fl1_local_persistence.ps1
```

Bu betik izole `afet360_fl1_verify_pgdata` volume'u ve `127.0.0.1:55439` portu üzerinde:
1. PostGIS 17-3.6 konteynerini başlatır,
2. `afet360_app` salt okunur rolünü oluşturur,
3. Alembic migration'larını `fl_0002_flood_geography_enrichment` sürümüne yükseltir,
4. `scripts/flood_fl1_ingest.py` betiğini **iki kez** (idempotency) çalıştırır,
5. `pytest tests/flood/test_fl1_postgis_integration.py -v` koşar,
6. `docker restart afet360_fl1_postgis_verify` sonrasında aynı testleri yeniden çalıştırarak veri kalıcılığını kanıtlar.
