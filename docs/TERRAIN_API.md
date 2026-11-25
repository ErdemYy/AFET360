# Salt okunur Terrain API sözleşmesi

`/api/v1/terrain` öneki altında yalnızca `GET` uç noktaları sunulur (`afet360_api.terrain.routes`). API istemciden dosya yolu almaz, yerel mutlak yolları sızdırmaz ve ham binary raster döndürmez.

| Yol | İçerik | Parametreler / Sınırlar |
| --- | --- | --- |
| `GET /api/v1/terrain/status` | Katalog durumu (`NOT_GENERATED`, `TERRAIN_AVAILABLE`, `ASSET_MISSING`), disk üzerindeki varlık sayısı, `automatic_collection_enabled=false`, `surface_type=DSM`, `vertical_datum=EGM2008` | — |
| `GET /api/v1/terrain/datasets` | Sürümlü DEM veri seti listesi, lisans, atıf, kısıtlamalar | `limit` (1–100), `offset` (0–10.000) |
| `GET /api/v1/terrain/datasets/{dataset_id}` | Tek DEM veri seti metadata ve provenance bağlantısı | UUID (yoksa `404`) |
| `GET /api/v1/terrain/assets` | Türetilmiş COG varlık listesi, `file_sha256`, `content_sha256`, `cog_valid`, `present_on_disk` | `dataset_id`, `asset_role`, `limit`, `offset` |
| `GET /api/v1/terrain/assets/{asset_id}` | Tek raster varlık detayı ve tam üretim manifesti | UUID (yoksa `404`) |
| `GET /api/v1/terrain/grids/{grid_id}/summaries` | 10 km veya 5 km grid topografik özet listesi | `quality_status` (`AVAILABLE`, `PARTIAL`, `NO_VALID_PIXELS`), `limit`, `offset` |
| `GET /api/v1/terrain/grids/{grid_id}/cells/{cell_id}` | Tek grid hücresinin yükseklik, eğim, dairesel bakı ve kapsam özeti | `grid_id`, `cell_id` (yoksa `404`) |
| `GET /api/v1/terrain/sample` | WGS84 koordinatından gerçek COG örnekleme (`AVAILABLE`, `NO_DATA`, `OUTSIDE_AOI`, `OUTSIDE_RASTER`, `ASSET_MISSING`) | `longitude` (`[-180,180]`), `latitude` (`[-90,90]`), `method` (`nearest` \| `bilinear`), opsiyonel `dataset_id` |

## Güvenlik ve bilimsel kurallar

- `aspect` örneklemesi `method=bilinear` istense dahi her zaman `nearest_only` yapılır; 359°/0° süreksizliği üzerinden doğrusal açı interpolasyonu yapılmaz.
- SQL statement timeout `1500 ms`; geçersiz koordinatlar `422`, bilinmeyen kimlikler `404` döner.
- `/sample` yanıtı 30 m DSM piksel örneğinin geodezik arazi ölçümü olmadığını açık `disclaimer` alanında bildirir.
