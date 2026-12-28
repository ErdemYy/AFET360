# AFET360 — LS-3 Pilot DEM Edinim Raporu (Copernicus DEM GLO-30)

**Tarih:** 2026-12-16  
**Aşama:** LS-3 — Terrain Conditioning Factors (Rize Doğu Karadeniz Pilotu)  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

---

## 1. Pilot Alan Seçimi ve Kapsam Gerekçesi

- **Nihai hedef:** Türkiye geneli (81 il, 4 UTM zonu `EPSG:32635..32638`).
- **LS-3 pilot bbox (WGS84):** `40.40–41.00 E, 40.80–41.20 N` (mevcut doğrulanmış 24 SoilGrids 2.0 rasterının tam kapsamı, `2.332,77 km²`).
- **Gerçek Zenodo 15017591 envanter kesişimi:** Toplam `10.206` poligondan **`1.211`** poligon (`Kaptanpasa_2015`: `67/67`, `Kaptanpasa_2017`: `1.142/1.142`, `Of`: `2/295`) doğrudan bu pilot bbox içindedir. Kalan `8.995` poligon (`Dogankent_2020`: `5.957` ≈ `%58,4`, `Hopa_2015`: `1.367`, `Besikduzu_2016`: `719`, `Persembe`: `633`, `Of` dışı: `293`, `Hopa_2012`: `26`) pilot kapsamı dışındadır ve asla sıfır değerle doldurulmaz.
- **Epizot dengesizliği notu:** `Dogankent_2020` tek başına envanterin `%58,4`'ünü oluşturduğundan gelecekte LS-5 aşamasında `episode-group weighting` ve `leave-one-event-out` doğrulaması planlanmıştır; pilot/holdout sınırları LS-3 aşamasında dondurulmamıştır.

---

## 2. Edinilen Copernicus DEM GLO-30 Pafta Manifesti

Mevcut AFET360 `afet360_api.terrain.download.download_tile_streaming` hattı (TLS doğrulamalı, yönlendirmesiz, allowlist host `copernicus-dem-30m.s3.amazonaws.com`) yeniden kullanılmıştır. Ulusal bulk DEM edinimi yapılmamıştır.

| Pafta Kimliği | Coğrafi Kapsam (WGS84) | Boyut (B / MiB) | ETag / MD5 Parity | SHA-256 (İlk 16) | Kaynak CRS / Dikey Datum |
|---|---|---:|---|---|---|
| `Copernicus_DSM_COG_10_N40_00_E040_00_DEM` | `40.0–41.0 E, 40.0–41.0 N` | `41.339.638` (`39,42 MiB`) | `aa9e7a9f9c32022ddc50fd0ac9039cba` (**PASS**) | `bee0e1aa32a70d8f` | `EPSG:4326` / `EGM2008` |
| `Copernicus_DSM_COG_10_N41_00_E040_00_DEM` | `40.0–41.0 E, 41.0–42.0 N` | `3.244.267` (`3,09 MiB`) | `9e2eee1bcc02b3eada7dc60fbf7c39b6` (**PASS**) | `4e142281772f6888` | `EPSG:4326` / `EGM2008` |
| **Toplam** | **2 pafta** | **`44.583.905` (`42,52 MiB`)** | **2/2 ETag/MD5 PASS** | Manifest JSON kayıtlı | **DSM (DTM değil)** |

- **Bütçe uyumu:** `42,52 MiB <= 100 MiB` onaylı transfer bütçesi (`%42,5` kullanım; retry `0`, hata `0`).
- **Lisans ve atıf:** Copernicus DEM Licence (açık, atıf zorunlu: `© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA`).
- **Bilimsel sınırlama:** Copernicus DEM GLO-30 bir **Digital Surface Model (DSM)** ürünüdür, çıplak yer yüzeyi (bare-earth DTM) değildir; Doğu Karadeniz'in yoğun orman örtüsü ve kıyı/vadi yapılaşması yükseklik, eğim ve eğrilik değerlerini etkiler.
