# AFET360 — AVALANCHE-2R Güvenlik ve Veritabanı QA Raporu

**Tarih:** 27 Aralık 2026 · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

---

## 1. `scripts/quality_security.py` Gitleaks İstisna Denetimi

- **AV-2 (Önce):** `scripts/avalanche_av2_acquire_sources.py` için `r'"source_key":\s*"[a-z0-9_]+",?'` geniş regex istisnası bulunuyordu; bu desen küçük harfli gerçek bir gizli anahtarın da istisna kapsamına girme riskini taşıyordu.
- **AV-2R (Sonra):** Regex tamamen kaldırıldı ve yalnızca kanıtlanmış 10 adet `"source_key": "..."` satırının **exact SHA-256 özeti** ile sınırlandırıldı (`scripts/avalanche_av2_pipeline.py` satırı zaten tek exact SHA-256 hash ile sınırlıydı). Dosya veya klasör genelinde hiçbir kontrol devre dışı bırakılmamıştır.

## 2. `compose.yaml` `max_locks_per_transaction=512` Denetimi

- **Gerekçe:** AFET360 çoklu afet şemasında (`science`, `operational`, `wildfire`, `earthquake`, `flood`, `landslide`, `meteorology`, `drought`, `avalanche`) toplam 160+ tablo ve ilişkili indeksler bulunmaktadır. Tek bir Alembic transaction içinde tam `upgrade head` veya `downgrade` + `CASCADE` işlemi varsayılan `max_locks_per_transaction=64` sınırını aşmaktadır.
- **Kaynak Etkisi:** `max_connections=32` altında `max_locks_per_transaction=512` artışı paylaşılan kilit tablosunda yaklaşık `512 × 32 × 270 B ≈ 4,4 MiB` ek bellek kullanır (`mem_limit: 768m` sınırının `%0,6`'sı). Güvenli ve gereklidir.

## 3. İzole PostGIS Veritabanı & Importer QA (Gerçek Docker `postgis/postgis:17-3.6`)

Geçici izole container (`afet360_test_av2r`, kalıcı kullanıcı DB'sine dokunulmadan, test sonunda `--rm` ile silindi) üzerinde yürütülen gerçek kontroller:

1. **Yakalanan ve Düzeltilen AV-2 Importer Hatası #1 (FK):** `scripts/avalanche_av2_import_isolated.py`, `avalanche_historical_events` eklemeden önce `avalanche.avalanche_dataset_revisions` üst satırını eklemeyi unutmuştu (`fk_av_event_dataset_revision` ihlali). AV-2R'de transactional olarak eklendi.
2. **Yakalanan ve Düzeltilen AV-2 Şema Kısıtı #2 (CHECK):** `av_0002` üzerindeki `chk_av_event_temporal_precision_parity` kısıtı `EXACT_HOUR`/`EXACT_DAY` için `event_time_utc IS NOT NULL` zorluyordu. `av_0003_historical_inventory.{sql,py}` içinde 6 AV-2R zaman aralığı kolonu eklenerek ve kısıt aralık-destekli güncellenerek (downgrade'de temiz geri dönüşle) giderildi.
3. **Doğrulanan Gerçek Sonuçlar:**
   - `upgrade head` → `downgrade av_0002_national_terrain` → `upgrade head` parity: **PASS**
   - SHA-256 doğrulamalı transactional import (`4ffa7a3e4b7e51296e5b6a693ce47374d715ea2495a42b89c4b38db6cd5b7ef2`): **PASS**
   - İkinci çalıştırmada idempotency (`events=11`, `source_records=13`, `uncertainty=11`, `revisions=11`, `terrain_matches=11`, `release_slope_nonnull=0`, `exact_day_midnight_fake=0`): **PASS**
   - `afet360_app` SELECT-only rol testi (`DELETE` engellendi): **PASS**
   - Boş DB API (`CONNECTED_EMPTY`) ve Dolu DB API (`CONNECTED_POPULATED`, tüm `/events/*` GET uçları `HTTP 200`): **PASS**
