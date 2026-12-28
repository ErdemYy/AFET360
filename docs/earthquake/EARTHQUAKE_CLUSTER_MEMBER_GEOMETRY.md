# AFET360 — Küme Üye ve Gürültü Geometrileri Sözleşmesi (EQ-BE2)

- **Yeni Uç Noktalar:**
  1. `GET /api/v1/earthquakes/clustering/runs/{run_id}/members-geojson` (sayfalı GeoJSON `FeatureCollection`, `limit <= 500`, `OGC:CRS84 (WGS84 lon,lat)`)
  2. `GET /api/v1/earthquakes/clustering/clusters/{cluster_id}/details` (gerçek üye örnekleminden büyüklük/derinlik dağılımı, zamansal aralık ve 2B yüzey fay yakınlığı)

## 1. Veri Bütünlüğü ve Gürültü Ayrımı

- Toplam `4` kalıcı kümelendirme çalışmasında **`26.052`** üye/gürültü kaydı (`ST-DBSCAN`: `11.026`, `DBSCAN`: `2.000`, `Exact Prim HDBSCAN`: `2.000`, `Approximate HDBSCAN`: `11.026`) gerçek `canonical_earthquake_events` geometrisiyle birleştirilir.
- `membership_type` her noktayı `ASSIGNED_MEMBER` veya `NOISE` olarak ayırır; `include_noise=false` veya `only_noise=true` ile ayrıştırılabilir. Eksik geometri varsa `geometry: null` ve `MISSING_GEOMETRY` döner; sahte koordinat üretilmez.
- `hull_or_rupture_extent = "NOT_FABRICATED_POINT_MEMBERS_ONLY"` — küme zarfı veya fiziksel kırık alanı uydurulmaz.
- ISC katkılı tüm olay geometrileri `LOCAL_RESEARCH_ONLY; PUBLIC_SERVING_FAIL_CLOSED_REQUIRED` kapsamındadır.
