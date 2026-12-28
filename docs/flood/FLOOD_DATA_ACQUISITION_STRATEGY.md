# AFET360 — Verimli Veri Edinim Stratejisi (Terabayt Tuzağını Önleme)

**Sürüm:** 1.0 (Phase FL-0)  
**Tarih:** 12 Aralık 2026  
**İlgili ADR:** [ADR 0013 — Veri Edinimi ve Depolama Sınırları](../adr/0013-flood-acquisition-and-storage-boundaries.md)

---

## 1. Orman Yangını VIIRS Deneyiminden Alınan Dersler

Muğla orman yangını (WF-4A) çalışmasında, NASA Harmony'nin VIIRS swaths üzerinde sunucu taraflı spatial subsetting desteklememesi nedeniyle `7.613` granül çifti için **~1,27 TiB** ham transfer zorunluluğu doğmuş ve Google Colab üzerinde 25 GiB oturumlarla uzun soluklu edinim gerekmiştir. Sel ve taşkın modülünde **tüm Türkiye (81 il)** kapsamına geçerken aynı terabayt tuzağına düşmemek mimari bir zorunluluktur.

---

## 2. Beş Edinim Mimarisinin Karşılaştırılması

| Seçenek | Tanım | Tahmini Ağ Transferi (TR 5–10 Yıl) | Kalıcı Disk | Pik Geçici Disk | Bilimsel Kapsam | Tekrarlanabilirlik | Karar |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **Seçenek A — Tam Ham Arşivler** | Ham Sentinel-1 SLC/GRD + tam küresel ERA5/GFS/IMERG | **> 5 – 20 TiB** | > 3 TiB | > 500 GiB | Tam | Düşük (yerel disk yetmez: 76 GiB boş) | **REDDEDİLDİ** |
| **Seçenek B — Mekânsal Alt Kümelenmiş Arşivler** | Yalnız Türkiye bbox kesitleri (CDS, EWDS, DEM, WorldCover, HydroSHEDS) | **~25 – 45 GiB** | ~10 – 18 GiB | ~4 – 8 GiB | Yüksek (statik + reanaliz) | Yüksek | **KISMEN UYGUN** (statik ve meteoroloji için) |
| **Seçenek C — Akışla Özellik Çıkarma (Stream-Process-Discard)** | STAC COG pencere-okuma, GFS `.idx` byte-range, işle-özetle-hamı sil | **~15 – 30 GiB** | ~2 – 5 GiB | **< 2 GiB** | Yüksek (olay + havza özetleri) | Yüksek (SHA-256 manifest ile) | **UYGUN** (uydu ve NWP için) |
| **Seçenek D — Resmî Ön-İşlenmiş Taşkın Ürünleri** | Copernicus GFM (20 m S1), CEMS Rapid Mapping, GloFAS v4, JRC GSW, GFD | **~8 – 15 GiB** | ~3 – 6 GiB | < 2 GiB | Fluvial yüksek; kentsel/ani sel sınırlı | Çok Yüksek | **BİRİNCİL ÖNCELİK** |
| **Seçenek E — Hibrit Çok Kaynaklı Mimari (ÖNERİLEN)** | **B (statik arazi/hidrografi/reanaliz) + D (GFM/CEMS/GloFAS) + C (olay-odaklı STAC COG / byte-range)** | **~22 – 42 GiB** *(Pilot 4 havza: ~4–8 GiB)* | **~8 – 16 GiB** *(Pilot: ~2–3 GiB)* | **<= 2 GiB** | **En Dengeli Ulusal Kapsam** | **Çok Yüksek (Tam Manifest)** | **SEÇİLEN MİMARİ** |

---

## 3. Zorunlu Verimlilik İlkeleri (FL-1..FL-6 İçin)

1. **Önce Metadata (Metadata-First):** Hiçbir raster veya zaman serisi, STAC/CMR/katalog sorgusuyla kesin dosya sayısı, tarih aralığı ve toplam bayt boyutu ölçülmeden indirilmez.
2. **Sunucu Taraflı Alt Kümeleme (Server-Side Subsetting):**
   - CDS ERA5-Land ve EWDS GloFAS: yalnızca Türkiye bounding box (`35.5°K–42.5°K, 25.5°D–45.0°D`) ve seçili değişkenler.
   - NASA GPM IMERG: Harmony / OPeNDAP sunucu taraflı kesit (yalnız olay pencereleri ve pilot havzalar).
   - NOAA GFS: `.idx` dosyasından yalnızca `APCP/TMP/PRMSL/SOILW` HTTP `Range` okuması.
3. **STAC + Cloud Optimized GeoTIFF (COG) Pencere Okuma:** Sentinel-1 RTC / Sentinel-2 / Copernicus DEM / WorldCover için tam sahne indirmek yerine havza poligonu penceresinde (`rasterio` HTTP range) okuma yapılır.
4. **Ön-İşlenmiş Ürün Önceliği:** Ham Sentinel-1 SAR işleme yerine ilk aşamada **Copernicus GFM**, **CEMS Rapid Mapping** ve **JRC GSW** kullanılır; ham SAR pencere okuması yalnızca GFM/CEMS'in kapsamadığı seçili pilot olaylarda devreye alınır.
5. **Stream-Process-Discard ve Sınırlı Geçici Disk:** Geçici indirme dizini (`.local/research/flood/temp/`) en fazla `2 GiB` ile sınırlandırılır; her parça işlenip Parquet/COG özeti ve SHA-256 manifesti yazıldıktan sonra ham geçici dosya atomik olarak temizlenir.
6. **İdempotent ve Devam Edilebilir Checkpoint:** Her edinim işi içerik-adresli önbellek (SHA-256), atomik JSON checkpoint ve üst-sınır bayt kotası (hard cap) ile çalışır.
