# ADR 0013 — Sel Modülü Veri Edinimi, Depolama Sınırları ve Terabayt Önleme Politikası

- **Durum:** Önerildi (Phase FL-0 — Kullanıcı kabulü beklenir)
- **Tarih:** 12 Aralık 2026
- **Kapsam:** AFET360 Modül 03 (`afet360_api.flood`)

## Bağlam

Muğla WF-4A VIIRS ediniminde sunucu taraflı spatial subsetting eksikliği nedeniyle ~1,27 TiB ham transfer gerekmiştir. Yerel geliştirme ortamında `76,00 GiB` boş disk ve `15,24 GiB` RAM bulunmaktadır. Ulusal ölçekte ham Sentinel-1 ve küresel NWP arşivlerinin yerel indirilmesi hem teknik olarak imkânsız hem de bilimsel olarak gereksizdir.

## Karar

1. **Hibrit Çok Kaynaklı Edinim (Seçenek E):**
   - Öncelik 1: Resmî ön-işlenmiş taşkın ürünleri (Copernicus GFM, CEMS Rapid Mapping, GloFAS v4, JRC GSW, GFD).
   - Öncelik 2: Sunucu taraflı alt kümeleme (CDS ERA5-Land Türkiye bbox, EWDS GloFAS, NASA Harmony/OPeNDAP IMERG, NOAA GFS `.idx` HTTP byte-range).
   - Öncelik 3: STAC + Cloud Optimized GeoTIFF (COG) pencere-okuma ve stream-process-discard (`<= 2 GiB` pik geçici disk).
2. **PostgreSQL vs. Dosya/Nesne Depolama Sınırı:**
   - PostgreSQL/PostGIS yalnızca vektör havzaları, olay kataloglarını, istasyon/havza zaman serilerini (yıl bazlı partitioned) ve SHA-256 manifest/metadata kayıtlarını saklar.
   - Büyük rasterlar (COG) ve ham ızgara serileri (Parquet/Zarr) `.local/research/flood/` (gelecekte S3/MinIO) altında tutulur; Git ve Graphify dışında kalır.
3. **Sert Kaynak Kapıları:** Disk boş alanı `15 GiB` altına düşerse veya belirlenen transfer kotası aşılırsa edinim fail-closed durur.

## Sonuçlar

- Ulusal Türkiye kapsamı için tahmini toplam ağ transferi `~27–39 GiB` (4 pilot havza için `~5,3 GiB`), kalıcı disk `~16–17 GiB` (pilotlar `~3,2 GiB`) düzeyinde tutulur.
