# AFET360 — MODEL-03E-ACQ-03: ISRIC SoilGrids 2.0 Kaynak Sicili ve Rize Arşiv Denetimi

**Tarih:** 2027-01-02 · **Dal:** `antigravity/model02-multihazard-kaggle-training` (PR #74) · **Checkpoint:** `84b65bb10d569007cbf969965fcb0ff0bee3362c`

---

## 1. Birincil Ulusal Kaynak Sicili

| Alan | Doğrulanmış Değer |
| --- | --- |
| **Sağlayıcı ve Ürün** | **ISRIC SoilGrids 2.0** (`250 m` küresel toprak özellikleri tahmini) |
| **Erişim Protokolü** | OGC WCS 2.0.1 (`https://maps.isric.org/mapserv?map=/map/<prop>.map`, `FORMAT=GEOTIFF_INT16`, DEFLATE sıkıştırmalı) |
| **Yerel Projeksiyon (CRS)** | `EPSG:152160` — Interrupted Goode Homolosine (`IGH`, eşit alanlı projeksiyon, `250,0 m × 250,0 m`) |
| **Lisans** | **`CC-BY-4.0`** (Creative Commons Attribution 4.0 International) |
| **Zorunlu Bilimsel Atıf** | Poggio, L. vd. (2021): *SoilGrids 2.0: producing soil information for the globe with quantified spatial uncertainty*, SOIL, 7, 217–240, `https://doi.org/10.5194/soil-7-217-2021` |
| **WebDAV Karşılaştırması** | `https://files.isric.org/soilgrids/latest/data/` üzerindeki `tileSG` dosyalarının sıkıştırmasız (`compression=None`, tek katman için `80,56 MiB`) olduğu canlı `HEAD`/`rasterio` testiyle doğrulanmış; sıkıştırmalı native `250 m` IGH GeoTIFF sağlayan WCS 2.0.1 tercih edilmiştir. |

---

## 2. Özellik, Derinlik, Birim ve Ölçek Katsayısı Sözleşmesi

| Özellik | Açıklama | Ham Birim | Ölçek Katsayısı | Dönüştürülmüş Birim | Geçerli Fiziksel Aralık | Seçilen Derinlikler |
| --- | --- | --- | ---: | --- | --- | --- |
| `clay` | Kil kütle kesri (`< 2 µm`) | `g/kg` | `0,1` | `%` | `0,0 – 100,0` | `0-5cm`, `30-60cm` |
| `sand` | Kum kütle kesri (`50–2000 µm`) | `g/kg` | `0,1` | `%` | `0,0 – 100,0` | `0-5cm`, `30-60cm` |
| `silt` | Silt kütle kesri (`2–50 µm`) | `g/kg` | `0,1` | `%` | `0,0 – 100,0` | `0-5cm`, `30-60cm` |
| `bdod` | İnce toprak hacim ağırlığı | `cg/cm³` | `0,01` | `g/cm³` | `0,05 – 2,65` | `0-5cm`, `30-60cm` |
| `soc` | Toprak organik karbonu | `dg/kg` | `0,1` | `g/kg` | `0,0 – 600,0` | `0-5cm`, `30-60cm` |
| `cfvo` | Kaba parça hacim kesri (`> 2 mm`) | `cm³/dm³` | `0,1` | `%_vol` | `0,0 – 100,0` | `0-5cm`, `30-60cm` |

> [!IMPORTANT]
> **Toprak Derinliği ≠ Ana Kaya Derinliği:** `0-5cm` ve `30-60cm` standart SoilGrids 2.0 üst/orta toprak profili katmanlarıdır (mevcut Rize `LS-P1` / `LS-P1R` ile tam uyumlu). Bu katmanlar **gerçek ana kaya derinliği**, **regolit kalınlığı** veya **mühendislik zemin derinliği** olarak yorumlanamaz.

---

## 3. Belirsizlik Katmanları Maliyeti (`Q0.05` / `Q0.95`)

- Bu fazda yalnızca `mean` katmanları edinilmiştir (`uncertainty_layers_acquired = false`).
- Kahramanmaraş pilot ölçümlerine göre `Q0.05` + `Q0.95` belirsizlik katmanlarının 12 ulusal katman için ek transfer maliyeti **`~318–389 MiB`** olarak hesaplanmıştır. Belirsizlik katmanları edinilmediğinden ölçülmüş belirsizlik haritası varmış gibi davranılmaz.

---

## 4. Mevcut Rize SoilGrids Arşivi Bağımsız SHA-256 Denetimi (`0 B` Tekrar İndirme)

- **Arşiv Konumu:** `AFET360/.local/landslide/quarantine/soilgrids_2_0_ebs_pilot/`
- **Bağımsız Doğrulama:** **`24 / 24`** GeoTIFF dosyası SHA-256 ile birebir doğrulandı (`612.154 B`, `0` uyuşmazlık, **`0 B`** tekrar indirme).
- **Manifest SHA-256:** `6a9e891c32ca54f365fa8bc189ab9fd3f9942dcfab5cfe8aeb981e096aad8983`
- **Kapsam Farkı:** Mevcut Rize pilotu yalnızca `4` özellik (`clay`, `sand`, `silt`, `bdod`), `2` derinlik (`0-5cm`, `30-60cm`), `3` kantil (`mean`, `Q0.05`, `Q0.95`) ve `EPSG:4326` projeksiyonuna sahipti (`soc` ve `cfvo` eksikti; ayrıca eski WCS çıktısında `nodata=null` olduğundan Karadeniz pikselleri `0` olarak kodlanmıştı). Yeni ulusal `ACQ-03` arşivi `6` özelliği de native `250 m` `IGH` projeksiyonunda kapsar ve `bdod > 0` kanonik toprak maskesiyle su/deniz piksellerini dışlar.
