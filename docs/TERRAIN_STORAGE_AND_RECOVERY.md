# Raster saklama ve kurtarma (recovery) politikası

## Yerel depolama düzeni

Tüm büyük binary DEM ve COG dosyaları Git ve Graphify dışında yerel `.local/terrain/` altında tutulur:
- `.local/terrain/raw/` — Değişmez (immutable) 6 adet ham Copernicus DEM GLO-30 1° × 1° paftası (`175,1 MB`).
- `.local/terrain/processed/mugla-v1/` — Doğrulanmış 4 adet `EPSG:32635` COG (`elevation.cog.tif`, `slope.cog.tif`, `aspect.cog.tif`, `hillshade.cog.tif`; toplam `189,6 MB`).
- `.local/terrain/manifests/` — `acquisition-plan.json` ve üretim manifestleri.
- `.local/terrain/temporary/` — İşlem sonrası temizlenen ara dosyalar (`mosaic`, tamponlu raster).
- `.local/terrain/qa/` — Yerel benchmark çıktıları (`mugla-benchmark.json`).

PostgreSQL `science.raster_assets.object_ref` sütunu yalnızca `.local/` köküne göreli güvenli yolları saklar (`^[a-zA-Z0-9][a-zA-Z0-9._/-]*$`, `..` yasak). `resolve_safe_asset_path` symlink kaçışı ve path traversal girişimlerini reddeder.

## Yedekleme ve kurtarma

- PostgreSQL yedeği (`pg_dump`) metadata, provenance, SHA-256 checksum ve 1.042 hücre özetini korur; büyük COG dosyaları DB yedeğine dahil edilmez.
- Diskte herhangi bir COG eksikse `/api/v1/terrain/status` `TERRAIN_AVAILABLE` yerine **`ASSET_MISSING`** döner ve `/api/v1/terrain/assets` içinde `present_on_disk=false` işaretlenir (izole testle doğrulandı).
- Ham paftalar yerel `.local/terrain/raw/` içinde mevcutsa `python -B -m scripts.terrain run-all --offline` komutu ağa çıkmadan 4 COG'u bit-düzeyinde aynı `file_sha256` ve `content_sha256` ile yeniden üretir (~57 sn) ve veritabanında `idempotent_replay=true` ile sıfır mükerrer kayıt bırakır.
- Ham paftalar da kaybedilirse `python -B -m scripts.terrain run-all` ile izinli AWS Open Data kaynağından yeniden edinim yapılır.
