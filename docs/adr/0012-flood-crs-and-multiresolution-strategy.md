# ADR 0012 — Ulusal Taşkın Analizi İçin Çoklu CRS ve Çoklu Çözünürlük Stratejisi

- **Durum:** Önerildi (Phase FL-0 — Kullanıcı kabulü beklenir)
- **Tarih:** 12 Aralık 2026
- **Kapsam:** AFET360 Modül 03 (`afet360_api.flood`) — [ADR 0010](0010-mugla-research-crs.md) üzerine ulusal genişleme

## Bağlam

Muğla orman yangını pilotunda tek bir UTM dilimi (`EPSG:32635`) ve 10 km / 5 km ızgaralar kullanılmıştır. Türkiye genelinde (25,6°D–44,8°D) tek bir UTM dilimi doğuda yüksek alan/mesafe bozulması üretir; ayrıca 10 km kare ızgara dar taşkın vadilerini temsil edemez.

## Karar

1. **Çoklu CRS Standardı:**
   - Depolama ve GeoJSON/API değişimi: `EPSG:4326` (WGS 84)
   - Ulusal eşit-alan istatistik ve havza alanı hesabı: `EPSG:3035` (LAEA Europe) veya Türkiye merkezli LAEA
   - Havza/pilot ölçekli metrik drenaj, HAND, eğim ve akış uzunluğu: ilgili havzanın merkez UTM dilimi (`EPSG:32635`, `32636`, `32637` veya `32638`)
   - Yalnız web görsel karo sunumu: `EPSG:3857` (bilimsel hesapta yasak)
2. **Görev-Temelli Çoklu Çözünürlük:**
   - Ulusal genel bakış: 25 Havza / HydroBASINS L6–L8 + GloFAS `0,05°` (~5 km)
   - Bölgesel tarama: MERIT Hydro ~90 m + ERA5-Land `0,1°` (~9 km)
   - Havza modelleme ve duyarlılık: Copernicus DEM GLO-30 (30 m) + ESA WorldCover / Sentinel-1/2 (10 m)
   - Lokal hidrolik senaryo: `<= 10 m` yalnız uygun veri bulunan pilot kesitlerde (`HYPOTHETICAL_SIMULATION`)

## Sonuçlar

- Dar Karadeniz vadileri ve geniş Meriç ovaları kendi fiziksel ölçeklerinde modellenir.
- Tüm raster ve vektör API yanıtları kullandığı CRS ve doğal çözünürlüğü açık metadata olarak taşır.
