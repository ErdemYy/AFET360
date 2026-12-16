# AFET360 — MET-8 Sayısal Hava Tahmini (NWP) Değişken Sicili

**Tarih:** 2026-12-16 | **Kod Kaynakları:** `nwp_ensemble.py`, `nwp_acquisition.py`

| Değişken | GRIB2 Kısa Adı / Seviye | Ham Birim | Normalize Birim | İstatistiksel İşleme / Birikim Semantiği |
|---|---|---|---|---|
| 2m Sıcaklık | `TMP:2 m above ground` | K (GDAL °C) | °C | Anlık (`INSTANTANEOUS`) |
| 2m Çiy Noktası / Bağıl Nem | `DPT` / `RH:2 m above ground` | K / % | °C / % | Anlık (`INSTANTANEOUS`) |
| 10m Rüzgâr Bileşenleri | `UGRD` / `VGRD:10 m above ground` | m/s | m/s | Anlık; hız hesabı yalnızca aynı run, valid time, seviye ve grid'de! |
| Rüzgâr Hamlesi | `GUST:surface` | m/s | m/s | Anlık/adım maksimumu; sürekli rüzgâr eşiğiyle karıştırılmaz! |
| Toplam Yağış | `APCP:surface` | kg/m² (= mm) | mm | GFS 6-saatlik kova birikimi (`6-12h`, `18-24h`...); farklı koşular arası fark yasaktır! |
| Deniz Seviyesi Basıncı | `PRMSL:mean sea level` | Pa | hPa | Anlık (`INSTANTANEOUS`) |

*Not:* Tüm ham eşik aşımlarında (`<0/≥30/≥35 °C`, `10/25/50 mm`, `15/20/25 m/s`) yağış için açık birikim süresi zorunludur (`compute_raw_exceedance_fraction`).
