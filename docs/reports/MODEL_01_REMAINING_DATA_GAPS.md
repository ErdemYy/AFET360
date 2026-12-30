# AFET360 — MODEL-01 Kalan Kritik Veri Eksikleri ve Somut Edinim Planı

**Tarih:** 29 Aralık 2026  
**Durum:** **`PLANNED_NOT_STARTED`** — Bu belgedeki kaynaklar için yeni büyük indirme başlatılmamıştır; AFAD, MGM, DSİ ve diğer kısıtlı sistemlere yetkisiz erişim yapılmaz.

---

## 1. Kritik Veri Kaynakları, Lisans Doğrulaması ve Transfer Planı

| Kaynak | Kapsam & Ürünler | Lisans & Erişim Durumu | Tahmini Transfer / Disk | Önerilen Ortam | Somut Edinim & Ön Koşul Planı |
| --- | --- | --- | --- | --- | --- |
| **NOAA ISD (Ulusal Saatlik İstasyon)** | `71/81` il (`150` istasyon meta mevcut; `7` pilot tamam) · `MET-P2`, `MET-P4`, `LS-P3`, `FL-P2` | **US Public Domain** (`APPROVED_OPEN`, HTTPS açık) | `~0,8–1,2 GiB` / `~2,0 GiB` | Kaggle CPU / Yerel CPU | Mevcut `14` istasyon-yıl pilotu atlanır; `2021–2025` için kalan `64` il istasyonları yıllık CSV olarak çekilip alan bazlı QC (`MET-1R`) uygulanır. |
| **Çok Mevsimli GEFS Hindcast / Reforecast** | `1–3` yıllık `31` üyeli ensemble · `MET-P2` (EMOS/QM kalibrasyonu) | **US Public Domain** (NOAA AWS Open Data S3, `APPROVED_OPEN`) | `~1,5–2,5 GiB` / `~3,5 GiB` | Kaggle CPU | Mevcut `8` GEFS günü atlanır; Türkiye kutusu byte-range GRIB2 subsetting ile yalnızca `T2m`, `U10/V10`, `APCP` çekilir. |
| **C3S SEAS5 ve SEAS5.1 (Ayrı Sistem Kapsamları)** | `SEAS5` (System 5, `1993–2016` hindcast, `25` üye) ve `SEAS5.1` (System 5.1, `2017–2025`, `51` üye) · `DR-P2` | **Copernicus C3S License (`CC-BY-4.0`)** (`APPROVED_OPEN`, CDS hesabı mevcut) | `~1,0–2,5 GiB` / `~3,0 GiB` | Colab / Kaggle CPU | **Kritik:** `SEAS5` ve `SEAS5.1` tek homojen seri gibi karıştırılmaz; sistem kırılımı (`system=5` vs `system=51`) ayrı metadata ve kalibrasyon katmanında tutulur. |
| **GloFAS v4 Reanalysis** | Günlük nehir debisi (`dis24`, `0,05°`, `1991–2025`, 239 HydroBASINS) · `FL-P2`, `DR-P4` | **Copernicus EWDS (`CC-BY-4.0`)** · **`EWDS_SEPARATE_AUTH_OR_TERMS_REQUIRED`** | `~1,5–2,0 GiB` / `~3,0 GiB` | Kaggle CPU / Colab | Ayrı EWDS portal kullanım koşulu onayı sonrası Türkiye bbox yıllık chunk çekimi. |
| **CEMS Rapid Mapping Taşkın Envanteri** | Türkiye geneli onaylı uydu taşkın izi poligonları · `FL-P1` | **`CC-BY-4.0`** (`APPROVED_OPEN`) | `~100–300 MiB` / `~0,5 GiB` | Yerel CPU | Mevcut `2` CEMS olayı korunur; `61` DFO kaydı `QUARANTINE_LICENSE` statüsünde kalır. Tüm açık Türkiye EMSR aktivasyon poligonları indekslenir. |
| **TÜİK İl Bazlı Tarımsal Veriler** | `81` il tahıl/ürün verim, ekili alan ve üretim (`1991–2025`) · `DR-P4` | **Açık Resmî İstatistik** (TÜİK açık web tabloları, atıf şartlı) | `~5–20 MiB` / `~50 MiB` | Yerel CPU | Kullanıcı onayıyla standartlaştırılmış CSV derlemesi ve `DR-8R` sızıntısız detrended verim anomalisi boru hattına bağlanması. |
| **Ulusal Heyelan ve Çığ Olay Envanterleri** | `81` il tarihli heyelan (`LS-P2/P3`) & çığ (`AV-P2`) olayları | **Açık akademik (`CC-BY`) + Kurumsal AFAD TABB (`LICENSE_OR_ACCESS_BLOCKED`)** | `~50–200 MiB` (açık akademik) | Yerel CPU | AFAD TABB için resmî akademik protokol gerekir; açık literatür / NASA GLC / EM-DAT doğrulamalı kayıtlar `source_record` + `canonical_event` ayrımıyla derlenir. |
| **MGM ve DSİ Gözlem Verileri** | Resmî meteoroloji istasyon/radar/kar (`MET-P1..P5`, `AV-P3`) & akım/baraj (`FL-P2..P4`, `DR-P4`) | **`LICENSE_OR_ACCESS_BLOCKED`** (Açık makine-okunur API & yeniden dağıtım izni yok) | `0 B` (Yetkisiz erişim yasak) | Kapsam dışı | Fail-closed korunur; yalnızca resmî kurumsal protokol ile açılabilir. Araştırmada açık uluslararası alternatifler kullanılır. |
| **Tsunami Mareograf & Yüksek Çözünürlüklü Kıyı Verileri** | 2017/2020 çok-istasyonlu `1-dk` mareograf dalga formları (`TS-P2`) + EMODnet tam kıyı + LiDAR DTM (`TS-P3`) | **IOC/PSMSL (`Open`), EMODnet (`CC-BY-4.0`)** · **LiDAR DTM & TUDES (`PHYSICAL_INPUTS_INSUFFICIENT` / `BLOCKED`)** | `~150–400 MiB` (açık IOC/EMODnet) | Yerel CPU | Açık IOC/PSMSL 2017/2020 dalga formu derlemesi ile `TS-P2` doğrulanır; `TS-P3` kurumsal LiDAR DTM ve dikey datum ağı olmadan kapalı kalır. |
