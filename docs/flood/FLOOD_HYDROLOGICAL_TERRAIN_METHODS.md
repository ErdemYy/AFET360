# AFET360 — Hidrolojik Arazi Koşullandırma ve Türev Yöntemleri (FL-1)

**Tarih:** 14 Aralık 2026  
**Algoritma Sürümü:** `afet360-flood-terrain-v1.0` (`apps/api/afet360_api/flood/terrain.py`)  
**Ortam:** Python `3.12.16`, NumPy `2.5.5`, Rasterio `1.5.2` (GDAL `3.12.2`), PyProj `3.8.0` (PROJ `9.8.1`), Shapely `2.1.2`.

## Uygulanan Deterministik İşlem Hattı

1. **Projeksiyon ve Pencereleme:** Her pilot DEM, doğal 30 m çözünürlükte kendi metrik UTM dilimine (`EPSG:32635` veya `EPSG:32636`) bilinear yeniden örnekleme ile dönüştürülür (sürekli yükseklik alanı). Kategorik/akış yönü rasterlarına asla bilinear uygulanmaz.
2. **Çukur Doldurma ve Düzlük Çözümü (`priority_flood_fill`):** Barnes vd. (2014) Priority-Flood algoritması (`flat_epsilon_m = 1e-4 m`) ile kapalı çukurlar hidrolojik olarak doldurulur ve düz alanlara hafif drenaj eğimi kazandırılır.
3. **Eğim (`compute_horn_slope`):** Horn (1981) 3×3 çekirdeği ile metrik hücre boyutunda (`30,0 m`) derece (`slope_deg`) ve yüzde (`slope_pct`) üretilir.
4. **D8 Akış Yönü (`compute_d8_flow_direction`):** ESRI 2'nin kuvvetleri kodlaması (`1,2,4,8,16,32,64,128`; `0=çıkış`, `255=nodata`).
5. **D8 Akış Birikimi (`compute_d8_flow_accumulation`):** Kahn topolojik sıralamasıyla hem **katkı sağlayan hücre sayısı** hem de **fiziksel katkı alanı (`m²`)** ayrı hesaplanır.
6. **Drenaj Ağı (`drainage_network`):** Belgelendirilmiş katkı alanı eşiği (`stream_area_threshold_km2 = 0,5 km²`).
7. **HAND (`compute_hand`):** Nobre vd. (2011) — akarsu hücrelerinden memba yönünde D8 bağlantılı ters-BFS ile hidrolojik olarak bağlı en yakın drenaj yüksekliği farkı (`m`). Basit "yükseklik − minimum" kısayolu kullanılmaz.
8. **TWI (`compute_twi`):** $\text{TWI} = \ln(\alpha / \tan\beta)$ ($\alpha$: birim kontur başına katkı alanı, `min_tan_slope = 1e-4` düz eğim tabanı açıkça kaydedilir; geçersiz/nodata pikseller asla `0` yapılmaz, `NaN` korunur).
9. **Akarsuya Uzaklık (`compute_distance_to_river_m`):** Metrik UTM ızgarası üzerinde 8-bağlantılı Dijkstra yayılımıyla metre cinsinden uzaklık (derece üzerinden mesafe hesabı yasaktır).

> **Bilimsel Sınır:** HAND ve TWI arazi göstergeleridir; doğrulanmış taşkın derinliği veya olasılığı değildir.
