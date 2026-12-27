# AFET360 — AVALANCHE-6 Veri Kalitesi ve Kaynak Bütçesi Raporu

**Tarih:** 27 Aralık 2026 · **Revizyon:** `av6.v1` · **Özet SHA-256:** `45f413e195138fc7daa1a982f9f626333d77bbeb0f83251d8c1f364e4707b85e`

## 1. Geometri, CRS ve Bütçe Kontrolleri

| Kontrol | Hedef / Sınır | Gerçek Ölçüm | Durum |
| --- | --- | --- | --- |
| Başlangıç PRA Geometri Geçerliliği | `%100` geçerli | `643/643` geçerli (`535` tam iç + `108` AOI-sınır) | **`PASS`** |
| Üretilen Güzergâh Geometri Geçerliliği | `%100` geçerli | `643/643` geçerli `LineString` | **`PASS`** |
| Senaryo Zarfı Geometri Geçerliliği | `%100` geçerli | `2.572/2.572` geçerli poligon | **`PASS`** |
| Yeni DEM İndirmesi | `0 B` | **`0 B`** | **`PASS`** |
| Yeni Dış Transfer (AvaFrame PyPI metadata) | `<= 180 MiB` (`<= 30 MiB` yazılım) | **`957.834 B` (`0,91 MiB`)** | **`PASS`** |
| Yeni Yerel Disk (`artifacts/` + summary) | `<= 1,5 GiB` | **`10,62 MiB`** | **`PASS`** |
| Peak OS RSS | `<= 2.048 MiB` | **`186,54 MiB`** | **`PASS`** |
| Çalışma Süresi / Thread / TLS | CPU-only, `<= 2` thread, TLS açık | `59,25 s`, `2` thread, TLS açık | **`PASS`** |
| Yerel İzole PostGIS Import | Docker açıksa çalıştır | Yerel Docker kapalı → **`NOT_RUN`** | `NOT_RUN` |
