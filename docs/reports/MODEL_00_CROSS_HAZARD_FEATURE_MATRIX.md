# AFET360 — MODEL-00 Çapraz Afet Özellik (Cross-Hazard Feature) Matrisi

**Tarih:** 29 Aralık 2026  
**Bilimsel Sınır:** Coğrafi eşleme (spatial crosswalk / alan ağırlıklı toplama), **fiziksel downscaling** veya **nedensellik kanıtı** değildir. Her özellik doğal çözünürlüğü (`native_resolution`) ve kesim zamanı (`feature_cutoff`) korunarak bağlanır.

---

## 1. Çapraz Afet Ortak Veri Yeniden Kullanım Matrisi

| Çapraz Akış | Özellik Grubu & Birimler | Kaynak Artifact | Doğal Grid | Hedef Grid | Spatial Crosswalk | Zamansal Çözünürlük | Feature Cutoff | Erişilebilirlik | Lisans | Sızıntı Riski |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Meteoroloji → Sel** | Günlük/saatlik yağış (`mm`), Rx1day, Rx5day, donma seviyesi (`m`) | MET-3 ERA5 günlük (`0/105` eksik) + GHCN/ISD | `0,25°` / nokta | HydroBASINS L6/L8 havza | Konservatif alan ağırlıklı havza ortalaması | Günlük / saatlik | `t_cutoff < t_flood_onset` | **KISMİ** (ERA5 ulusal bekleniyor) | CC-BY-4.0 / Public Domain | Yüksek (olay günü toplam yağış sızıntısı engellenmeli) |
| **Meteoroloji → Heyelan** | 24/48/72 saat öncül yağış (`mm`), 15–30 günlük kümülatif yağış (`mm`), sıcaklık (`°C`) | LS-4 Open-Meteo ERA5 (`5` epizot) + MET-3 ERA5 günlük | `0,25°` / `0,10°` | Yamaç birimi / `30 m` pilot | En yakın hücre + yükseklik farkı (`Δz`) kaydı (downscaling yok) | Saatlik / günlük | `t_cutoff <= t_onset - 24h` | **PİLOT** (5 epizot; ulusal ERA5 bekleniyor) | CC-BY-4.0 | Orta-Yüksek (reanalysis olay sonrası bilgi taşır) |
| **Meteoroloji → Çığ** | Kar yağışı SWE (`mm w.e.`), saatlik rüzgâr (`m/s`, derece), `ΔT6/12/24` (`°C`), RoS | AV-5R ERA5-Land (`4.320` saat) + MET-7 GHCN/ISD | `0,10°` / nokta | 643 PRA poligonu (`723` benzersiz bağ) | Çok-hücreli alan kesişimi (`is_downscaling_model=false`) | Saatlik | `t_cutoff < t_episode_peak` | **PİLOT** (3 kış epizodu / 6 pilot) | ECMWF CC-BY-4.0 | Yüksek (`EPISODE_PERIOD_SUMMARY` ≠ tetikleyici) |
| **Meteoroloji → Orman Yangını** | T2m (`°C`), RH (`%`), 10m rüzgâr (`m/s`), yağış (`mm`), FWI bileşenleri | MET-3 ERA5 + Muğla ERA5/Open-Meteo (`WF-DATASET-R2`) | `0,25°` / `0,10°` | Muğla `229` (10 km) / `813` (5 km) hücre | Alan ağırlıklı crosswalk (`EPSG:32635`) | Saatlik / günlük | `t_cutoff <= t_ignition - 1 gün` (12:00 UTC FWI) | **WF-DATASET-R2 BEKLER** | CC-BY-4.0 | Yüksek (yangın sonrası günlük Tmax sızıntısı) |
| **Kuraklık → Orman Yangını** | SPI-1/3/6, SPEI-3/6, SSMI kök bölgesi (`z-skor`), MODIS VCI/NDVI | DR-2R/3R/4R aktif V2 NPZ (`8.258` hücre) | `0,10°` aylık | Muğla `229`/`813` hücre & 81 il | Konservatif alan kesişimi (`0,10°` → `10 km/5 km`) | Aylık | Önceki tamamlanmış ay (`month(t) - 1`) | **HAZIR (81 İL)** | ECMWF CC-BY-4.0 | Düşük (tamamlanmış önceki ay kullanılırsa `0` sızıntı) |
| **Kuraklık Toprak Nemi → Sel / Heyelan** | `swvl1`–`swvl4` (`m³/m³`), SSMI-1/3 (`z-skor`) | DR-4R `era5_land_turkiye_ssmi_rootzone_1989_2025.npz` | `0,10°` aylık | HydroBASINS L6 / Rize yamaç birimleri | Alan ağırlıklı kesişim | Aylık (günlük CDS beklemede) | Önceki tamamlanmış ay (`month(t) - 1`) | **HAZIR (AYLIK)** / Günlük beklemede | ECMWF CC-BY-4.0 | Düşük (aylık öncül nem); günlük için `t-1` şart |
| **Deprem → Tsunami** | Hiposantr (`lat, lon, depth km`), $M_w$, doğrultu/eğim/kayma açısı (`strike/dip/rake`) | EQ-2/4 katalog + TS-3 USGS `90` $M\ge6$ + moment tensörleri | Nokta / sonlu fay | 4 deniz havzası (`GEBCO`/`EMODnet`) | Okada (1985) analitik deniz tabanı deformasyonu | Olay bazlı | İlk sismik çözüm ($t_0 + \text{dk}$) vs nihai GCMT ayrımı | **HAZIR (ARAŞTIRMA)** | Public Domain / CC-BY-4.0 | Orta (nihai GCMT ≠ erken uyarı çözümü) |
| **Deprem → Heyelan** | Episantr mesafesi (`km`), GEM aktif fay mesafesi (`km`), ESHM20/ASB14 referans kaya PGA (`g`) | EQ-5 GEM GAF (`215` fay) + EQ-BE3 ESHM20 (`252` eğri, `8` COG) | Fay / `0,10°`–COG | Yamaç birimi / 81 il | En yakın fay mesafesi + PGA enterpolasyonu | Statik / olay bazlı | Olay öncesi statik veya anaşok $t_0$ | **KISMİ** (Ege yoğun; ulusal ShakeMap yok) | CC-BY-4.0 / CC-BY-SA-4.0 | Düşük (statik PGA); sismik olayda anaşok anı |
| **Arazi (DEM) → 5 Afet** | Yükseklik (`m`), eğim (`°`), bakı (`°`), eğrilik, HAND (`m`), TWI, Winstral `Sx` | Copernicus DEM GLO-30 (Muğla 6, Rize 17 COG, Çığ 19, Kıyı 51) | `30 m` | Afet bazlı ızgara / yamaç birimi | Piksel istatistiği (ort/std/yüzdelik; `0` BYTEA) | Statik (2011–2015 TanDEM-X) | Statik (olay sonrası arazi değişimi not edilir) | **PARÇALI PİLOT** (~87 pafta; ulusal eksik) | Copernicus Open | Düşük (büyük heyelan/baraj sonrası DSM farkı not edilmeli) |

---

## 2. En Yüksek Çapraz Kaldıraçlı 3 Veri Varlığı

1. **Mevcut Hazır Kaldıraç (`0 B` ek transfer):** `DROUGHT-2R/3R/4R/7R` ulusal `0,10°` aylık ERA5-Land V2/V3 arşivi (**81 il**) — hemen Orman Yangını yanıcı nemi, Sel öncül toprak nemi ve Heyelan mevsimsel nem bağlamı için yeniden kullanılabilir.
2. **En Kritik Yeni Ortak Kaldıraç (`~1,1–1,25 GiB`):** `MET-3` 35 yıllık ulusal günlük ERA5 istatistikleri (`105/105`) — **6 afeti** (Meteoroloji, Kuraklık/Flaş Kuraklık, Sel, Heyelan, Çığ, Orman Yangını) aynı anda besler.
3. **İkinci Kritik Yeni Ortak Kaldıraç (`~1,5–2,5 GiB`):** Ulusal Copernicus DEM GLO-30/90m türev paketi — **5 afeti** (Sel, Heyelan, Çığ, Orman Yangını, Meteoroloji) tek standartta birleştirir.
