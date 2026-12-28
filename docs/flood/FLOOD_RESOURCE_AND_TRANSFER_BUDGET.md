# AFET360 — Kaynak, Ağ Transferi ve Hesaplama Bütçesi Tahmini

**Sürüm:** 1.0 (Phase FL-0)  
**Tarih:** 12 Aralık 2026  
**Not:** Ölçülen değerler `(ÖLÇÜLEN)` ve kuramsal tahminler `(TAHMİNİ)` olarak açıkça ayrılmıştır. FL-0'da toplu indirme başlatılmamıştır.

---

## 1. Yerel Donanım Envanteri (ÖLÇÜLEN — 12 Aralık 2026)

| Bileşen | Ölçülen Değer | FL-1..FL-7 İçin Yeterlilik |
| --- | --- | --- |
| **CPU** | AMD Ryzen 7 7735HS (8 fiziksel çekirdek / 16 mantıksal iş parçacığı) | CPU öncelikli tabular ML, hidrolojik modelleme (GR4J/HBV), raster/COG işleme için yeterli |
| **RAM** | `15,24 GiB` toplam (`~4,09 GiB` ölçüm anında boş) | Parçalı (chunked) raster/Parquet işleme zorunlu; bellek içi tam Türkiye 30 m mozaik yasak |
| **Disk (`C:\`)** | `76,00 GiB` boş (`399,78 GiB` dolu) | **Kritik kısıt!** Seçenek E (Hibrit) ile 4 pilot havza (`~2–3 GiB`) ve ulusal özet (`~8–16 GiB`) güvenle sığar; Seçenek A (TB) imkânsızdır |
| **GPU** | Yerel ağır derin öğrenme bütçesi varsayılmaz (ADR 0004: CPU önceliği) | İsteğe bağlı derin öğrenme (LSTM/U-Net) gerekirse yalnızca sınırlı pilot veya ayrı bulut oturumu |

---

## 2. Veri Katmanı Bazlı Transfer ve Depolama Bütçesi (Seçenek E — Hibrit)

| Katman / Kaynak | Ölçülen Referans | Pilot (4 Havza) Transfer / Disk (TAHMİNİ) | Ulusal (81 İl / 25 Havza) Transfer / Disk (TAHMİNİ) | Pik Geçici Disk |
| --- | --- | --- | --- | --- |
| **FL-0 Metadata Probları (29 uç nokta)** | **`122,07 KiB` (ÖLÇÜLEN)** | — | — | `0 B` |
| **HydroBASINS / HydroRIVERS + İdari Sınırlar** | — | `0,50 GiB` / `0,15 GiB` | `0,55 GiB` / `0,20 GiB` | `0,55 GiB` |
| **MERIT Hydro (~90 m Türkiye paftaları)** | — | `0,40 GiB` / `0,35 GiB` | `1,50 GiB` / `1,20 GiB` | `0,50 GiB` |
| **Copernicus DEM GLO-30 (30 m COG)** | Muğla 6 pafta = `175,1 MiB` *(ÖLÇÜLEN, Phase 3C)* | `0,50 GiB` / `0,60 GiB` | `3,00 GiB` / `4,50 GiB` *(~105 pafta)* | `0,50 GiB` |
| **ESA WorldCover 2021 (10 m COG)** | Muğla 1 pafta = `93,39 MiB` *(ÖLÇÜLEN, Phase 4A)* | `0,40 GiB` / `0,30 GiB` | `1,80 GiB` / `1,50 GiB` *(~18 pafta)* | `0,30 GiB` |
| **ISRIC SoilGrids 2.0 (250 m WCS)** | — | `0,10 GiB` / `0,08 GiB` | `0,50 GiB` / `0,35 GiB` | `0,20 GiB` |
| **JRC Global Surface Water (30 m)** | — | `0,15 GiB` / `0,12 GiB` | `0,80 GiB` / `0,50 GiB` | `0,20 GiB` |
| **OSM Türkiye (`turkey-latest.osm.pbf`)** | **`626,1 MiB` (ÖLÇÜLEN Content-Length)** | `0,61 GiB` / `0,30 GiB` | `0,61 GiB` / `1,20 GiB` | `0,65 GiB` |
| **ERA5-Land (CDS, 5–10 yıl TR / Pilot)** | Muğla 73 ay = `337,92 MiB` *(ÖLÇÜLEN, WF-4A)* | `0,80 GiB` / `0,50 GiB` | `8,00–12,00 GiB` / `3,50 GiB` | `1,00 GiB` |
| **GloFAS v4 (EWDS / Open-Meteo, 10–20 yıl)** | — | `0,30 GiB` / `0,15 GiB` | `3,00–4,00 GiB` / `1,20 GiB` | `0,50 GiB` |
| **CEMS + GFD + GFM (Olay Bazlı Uydu)** | — | `1,00 GiB` / `0,45 GiB` | `4,00–6,00 GiB` / `1,80 GiB` | `1,00 GiB` |
| **GPM IMERG (Olay Pencereleri, Harmony)** | — | `0,50 GiB` / `0,20 GiB` | `3,00–8,00 GiB` / `1,50 GiB` | `0,50 GiB` |
| **TOPLAM (Seçenek E — Hibrit)** | — | **`~5,3 GiB` transfer / `~3,2 GiB` disk** | **`~27 – 39 GiB` transfer / `~16 – 17 GiB` disk** | **`<= 2,0 GiB`** |

---

## 3. Bellek, İşlemci ve Risk Kısıtları

- **RAM Tavanı:** Her veri işleme adımı en fazla `4 GiB` RAM tüketecek biçimde `rasterio` pencere-okuma (`windowed read`, 1024×1024 bloklar) ve `Parquet` havza-parçalı işleme ile tasarlanmalıdır.
- **Disk Güvenlik Eşiği:** Disk boş alanı `15 GiB` altına düşerse tüm edinim betikleri otomatik durur (`fail-closed`).
- **Mevcut İş Yükleriyle Sıfır Çakışma:** Google Colab VIIRS edinimi ve yerel Docker PostgreSQL volume'u üzerinde hiçbir ek yük oluşturulmaz.
