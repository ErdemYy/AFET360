# AFET360 — Çığ Modülü Canlı Veri ve Prospektif Yakalama Planı (`AVALANCHE_PROSPECTIVE_CAPTURE_PLAN`)

**Tarih:** 27 Aralık 2026 · **Durum:** Sözleşme / Tasarım (`live_downloader_active = false`, `live_forecast_service_active = false`)

| Kaynak Kategorisi | Cadence | Yayın Gecikmesi (dk) | Erişim İzni | Revizyon Politikası | Lisans | Kalite Kontrolü | Tazelik SLA (saat) | Yedek (Fallback) Planı |
| --- | --- | ---: | --- | --- | --- | --- | ---: | --- |
| **Yüzey Meteorolojik Gözlemler** | Saatlik | `30` | MGM Kurumsal Anlaşma | Append-only QC bayraklı | Kurumsal / WMO Açık | Aralık/sıçrama/donma düzeyi tutarlılığı | `2` | Açık NOAA ISD/METAR (vadi sapması işaretli) |
| **Yüksek İrtifa Meteoroloji** | Saatlik | `30` | `BLOCKED_PERMISSION_REQUIRED` (MGM Alpin) | Sürümlü istasyon metadata | Kurumsal Kısıtlı | Kırağı/buzlanma sensör donma tespiti | `2` | Fail-closed (sentetik ikame yok) |
| **Kar Örtüsü Uydu Ürünleri** | Günlük MODIS / 5g S2 | `360` | Açık STAC / Earthdata | Koleksiyon sürümü sabit | Açık / CC-BY-4.0 | Native bulut/QA maskesi + çift payda | `24` | `CLOUD_OBSCURED` / `UNOBSERVED` açık rapor |
| **Kar Derinliği ve SWE** | Günlük / 6s Analiz | `180` | `BLOCKED_PERMISSION_REQUIRED` (MGM/DSİ) | Append-only vintage ID | Kurumsal Kısıtlı | Yoğunluk `50–600 kg/m³` & `SWE = d × ρ` | `12` | Yalnız makro ERA5-Land (`RETROSPECTIVE_RESEARCH_ONLY`) |
| **Kar Paketi Stratigrafisi** | Haftalık + Fırtına Sonrası | `1.440` | Kurumsal Saha Ağı Gerekli | CAAML XML sürümlü | Kurumsal Araştırma | Fierz et al. (2009) tane/sertlik/ECT-PST | `72` | `snowpack_stability_validated=false` korunur |
| **Sayısal Hava Tahmini (NWP)** | 6 Saatlik (`00/06/12/18Z`) | `240` | Açık ECMWF IFS / NOAA GFS | Değişmez init-time arşivi | CC-BY-4.0 / Kamu Malı | Strict-as-of `pub <= cutoff` & `init <= valid` | `8` | Kesim öncesi vintage yoksa fail-closed |
| **Ensemble Tahminler** | 6–12 Saatlik | `300` | Açık NOAA GEFS / ECMWF ENS | Değişmez üye arşivi | CC-BY-4.0 / Kamu Malı | Üye muhasebesi; ham oran ≠ kalibre olasılık | `12` | Deterministik NWP (`ensemble_available=false`) |
| **Kurum İzinli Çığ Envanteri** | Olay Bazlı + Sezon Denetimi | `1.440` | `BLOCKED_PERMISSION_REQUIRED` (AFAD TABB) | Kanonik uzlaştırma (auto-merge yok) | Kurumsal Anlaşma | 10-alan şema + poligon vs merkez ayrımı | `168` | Yalnız hakemli CC-BY literatür |
| **Resmî Çığ Uyarıları** | Günlük Kış Bülteni | `60` | `BLOCKED_PERMISSION_REQUIRED` (MGM/AFAD) | Değişmez bülten arşivi | Resmî Kurumsal | Birebir ayrı gösterim; AFET360 uyarı üretmez | `24` | `official_avalanche_warning=false` kalıcı |
