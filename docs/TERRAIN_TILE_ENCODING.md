# AFET360 — Topografya Karo Kodlaması (Terrarium RGB & RGBA)

## 1. 3B Arazi İçin MapLibre Terrarium RGB Kodlaması

MapLibre GL JS `raster-dem` kaynağı `encoding: "terrarium"` kullanır (`apps/api/afet360_api/terrain/display.py`):

$$h = (R \times 256) + G + \frac{B}{256} - 32768$$

- **Ters Kodlama:** $v = \text{clip}(h + 32768,\; 0,\; 65535.996)$, $R = \lfloor v / 256 \rfloor$, $G = \lfloor v \rfloor \bmod 256$, $B = \lfloor (v - \lfloor v \rfloor) \times 256 \rfloor$.
- **Hassasiyet:** `test_terrain_display.py` birim testinde tam gidiş-dönüş (encode → decode) hatası $\le 0.0025\text{ m}$ olarak doğrulanmıştır.
- **NoData / AOI Dışı Koruması:** Bilimsel COG'daki `-9999.0` NoData pikselleri 3B ağda uçurum/çökme yaratmaması için Terrarium kodlamasında düz deniz seviyesi tabanına (`0.0 m` → RGB `[128, 0, 0]`) sabitlenir.
- **Sıkıştırma:** Kayıpsız 256×256 RGB PNG (`encode_png`, saf Python + `zlib`, ek bağımlılık yok).

## 2. RGBA Görselleştirme Renk Haritaları

| Katman | Kaynak COG | Birim / Aralık | Renk Haritası | NoData / Düz Piksel |
| --- | --- | --- | --- | --- |
| `elevation` | `elevation.cog.tif` | m (EGM2008), 0 – 3.000 m | Hipsometrik (kıyı teal → vadi yeşil → orta sarı/ochre → dağ kahve → zirve açık gri) | Şeffaf (`alpha = 0`) |
| `slope` | `slope.cog.tif` | Derece (Horn 1981), 0° – 75°+ | Sıralı algısal (koyu slate → teal → yeşil → amber → turuncu → koyu kırmızı) | Şeffaf (`alpha = 0`) |
| `aspect` | `aspect.cog.tif` | Derece (UTM 35N grid kuzeyi saat yönü), 0° – 360° | Döngüsel (0° = 360° sürekli: K mavi → D yeşil → G amber → B pembe → K mavi); `nearest` örnekleme | AOI içi düz piksel (`aspect = -1` / geçerli elevation): nötr slate `(123, 138, 151, 185)`; AOI dışı NoData: şeffaf |
| `hillshade` | `hillshade.cog.tif` | `uint8` 1 – 255 (`0 = NoData`) | Gri tonlama, Azimuth 315°, Altitude 45°, `z = 1` | `0` değeri şeffaf (`alpha = 0`) |

## 3. Eşyükselti Çizgileri (`contours`)

- `elevation.cog.tif` üzerinde ~300 m indirgenmiş özet ızgarada (marching squares) gerçek kontur çizgileri çıkarılır ve WGS84 (`EPSG:4326`) `FeatureCollection` olarak döndürülür.
- Desteklenen aralıklar: `100 m`, `200 m` (varsayılan), `250 m`. Her 500 m konturu kalın indeks çizgisi olarak vurgulanır.
