# AFET360 — AVALANCHE-9 Canlı Veri Entegrasyon Planı (`AVALANCHE_9_LIVE_DATA_INTEGRATION_PLAN`)

**Tarih:** 27 Aralık 2026 · **Genel Durum:** **`CONTRACT_ONLY_NOT_ACTIVE`** · **Sürekli Veri İndirme Servisi:** `KAPALI (live_downloader_active=false)`

> **Not:** Aşağıdaki güncelleme sıklığı, yayın gecikmesi ve beklenen freshness değerleri operasyonel planlama **tahminleridir (`ESTIMATED_PLANNING_TARGET`)**; doğrulanmış sağlayıcı SLA garantisi olarak sunulmaz.

## 9 Canlı / Prospektif Veri Akışı Teknik Devir Sözleşmesi

| # | Akış Kategorisi | İzin Durumu | Resmî Kaynak / Ürün & Çözünürlük | Güncelleme Sıklığı (Tahmini) | Yayın Gecikmesi (Tahmini) | Beklenen Freshness (Tahmini) | Native Grid & Strict-as-of | Revizyon / Retry / Bütçe & Arşiv Politikası |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Yüzey Meteoroloji Gözlemleri | `INSTITUTIONAL_AGREEMENT_REQUIRED_MGM` | MGM Otomatik İstasyonlar (nokta) / Yedek: NOAA ISD/METAR | Saatlik | ~30 dk | <= 2 sa | Nokta istasyon · `obs_time <= pub_time <= cutoff` | Append-only QC bayraklı; üstel backoff (max 3); ham veri Git dışı yerel arşiv |
| 2 | Yüksek İrtifa (`>=2000 m`) Meteoroloji | `BLOCKED_PERMISSION_REQUIRED_MGM_ALPINE` | MGM Yüksek İrtifa Ağı (nokta) | Saatlik | ~30 dk | <= 2 sa | Nokta istasyon · fail-closed (sentetik ikame yok) | Sürümlü istasyon metadata'sı; buzlanma/donma QC; erişim engeli: kurumsal izin |
| 3 | Uydu Kar Örtüsü Ürünleri | `OPEN_VERIFIED_STAC_OR_EARTHDATA` | MODIS `MOD10A1/MYD10A1` (`500 m`) & Sentinel-2 L2A (`10–20 m`) | Günlük / 5 gün | ~360 dk | <= 24 sa | Native sinüzoidal / UTM · `pub_time <= cutoff` | Koleksiyon sürümü sabit; bulut maskesi zorunlu; kota: <= 250 MiB/sezon |
| 4 | Kar Derinliği ve SWE | `BLOCKED_PERMISSION_REQUIRED_MGM_DSI` | MGM / DSİ Kar Ölçüm İstasyonları (nokta) | Günlük / 6 sa | ~180 dk | <= 12 sa | Nokta · ERA5-Land yalnız `RETROSPECTIVE_RESEARCH_ONLY` | Append-only vintage ID; fiziksel yoğunluk `50–600 kg/m³` QC |
| 5 | Kar Paketi Stratigrafisi | `INSTITUTIONAL_FIELD_NETWORK_REQUIRED` | Saha Kar Profili Ağı (CAAML XML, Fierz et al. 2009) | Haftalık / fırtına sonrası | ~1.440 dk | <= 72 sa | Yamaç/profil noktası · `pub_time <= cutoff` | Sürümlü CAAML; eksikse `weak_layer_observed=false` korunur |
| 6 | Sayısal Hava Tahmini (NWP) | `OPEN_VERIFIED_ECMWF_IFS_AND_NOAA_GFS` | ECMWF IFS Open Data (`0,25°`) & NOAA GFS (`0,25°`) | 6 saatlik (`00/06/12/18Z`) | ~240 dk | <= 8 sa | Native `0,25°` · `init <= pub <= cutoff <= target_valid` | Değişmez init-time arşivi; tek eşzamanlı indirme; TLS zorunlu |
| 7 | Ensemble Tahminleri | `OPEN_VERIFIED_NOAA_GEFS_AND_ECMWF_ENS` | NOAA GEFS (`31` üye, `0,25°–0,5°`) & ECMWF ENS (`51` üye) | 6 / 12 saatlik | ~300 dk | <= 12 sa | Native `0,25°–0,5°` · strict-as-of zorunlu | Değişmez üye arşivi; ham üye oranı != kalibre olasılık |
| 8 | Kurumsal Tarihsel Çığ Envanteri | `BLOCKED_PERMISSION_REQUIRED_AFAD_TABB` | AFAD TABB (olay + poligon) | Olay bazlı / sezonluk | ~1.440 dk | <= 168 sa | Poligon/nokta · kesin poligon vs sentroid ayrımı | Kanonik uzlaştırma (`auto_merge=false`); gizli/KVK filtreli arşiv |
| 9 | Resmî Çığ Uyarıları | `BLOCKED_PERMISSION_REQUIRED_MGM_AFAD` | MGM / AFAD Günlük Kış Çığ Bülteni | Günlük (kış) | ~60 dk | <= 24 sa | Bölgesel/il bülteni · değişmez yayımlama arşivi | Birebir ayrı gösterim; AFET360 asla resmî uyarı üretmez (`official_avalanche_warning=false`) |
