# AFET360 — MODEL-03 Önceliklendirilmiş Veri Edinim Matrisi

- **Tarih:** 1 Ocak 2027
- **Edinim Durumu:** **`NOT_STARTED_APPROVAL_REQUIRED`** *(Bu matris planlama amaçlıdır. Açık kullanıcı onayı olmadan `0 B` yeni büyük veri indirmesi yapılır. Ham VIIRS, DEM ve GFS tekrar indirmesi yapılmaz.)*

---

## 1. Öncelik Sıralı Veri Edinim ve Hazırlık Matrisi

| Öncelik | Paket ID | Hedef Afet(ler) | Kaynak & Erişim Tipi | Lisans | Tahmini Transfer / Disk | Beklenen Bilimsel & Kapsama Katkısı | Kabul Kriteri (QA Kapısı) | Kullanıcı Onayı |
| :-: | --- | --- | --- | --- | --- | --- | --- | :-: |
| **P0 (Aktif)** | `M03-DATA-01` | `MET-P1`, `WF`, `FL`, `LS`, `AV` | Copernicus CDS Günlük ERA5 (`101` kalan paket — mevcut `run-loop`) | `CC-BY-4.0` (Açık) | `~155 MiB` *(mevcut `1 GiB` bütçe içinde)* | 81 il `1991–2025` günlük `Tmax/Tmin/PRCP`; `MET-P1` engelini kaldırır | `105/105 VERIFIED_COMPLETE`, 13-kapılı QA, `0` NaN, `Tmin<=Tmax`, `prcp>=0` | **Önceden Onaylı (Kullanıcı `run-loop`)** |
| **P0 (`0 B`)** | `M03-DATA-00` | `DR-P2` (81 il / 115 havza) | Mevcut yerel `DR-2R/3R/4R/7R` NPZ arşivleri (yeniden kullanım) | `CC-BY-4.0` (Açık) | **`0 B`** yeni indirme | Ulusal `81` il + `115` havzada ayrı SPI/SPEI/SSMI/SRI modellemesi | Train-only (`1991–2015`) indeks refit, `embargo >= max(L, k-1)`, SHA-256 parity | **Eğitim İçin Ayrı Onay Gerekli** |
| **P1** | `M03-DATA-02` | `FL-P3` (Akım/Debi Araştırma) | Copernicus EWDS **GloFAS v4** tarihsel akım (`1991–2025`, Türkiye bbox) | `CC-BY-4.0` (Açık) | `120–250 MiB` | `239` HydroBASINS L6 için hidrolojik akım araştırma serisi *(AGİ yerine geçmez)* | Grid/havza hizalaması, `m³/s >= 0`, `0` NaN, SHA-256 & `model_output != gauge` etiketi | **Yeni Onay Gerekli** |
| **P1** | `M03-DATA-03` | `WF-P1R` (Muğla + Çok-İl) | MODIS / AppEEARS **VCI / VHI / NDVI** (`16`-günlük kompakt özet, Muğla + 4 test ili) | NASA Açık (Public Domain) | `40–90 MiB` | `WF-P1` eksik bitki stresi kovaryatını tamamlar; Muğla dışı test imkânı | `0` ham VIIRS tekrarı, bulut/QA maskeleme, kronolojik `t-1` hizalama | **Yeni Onay Gerekli** |
| **P1** | `M03-DATA-04` | `FL-P1/P2` | **Copernicus EMS Rapid Mapping** Türkiye tüm taşkın aktivasyonları (vektör ayak izleri) | Copernicus Açık | `15–50 MiB` | Doğrulanmış yüksek çözünürlüklü taşkın poligonları + gözlem zaman damgası | Kesin poligon geometrisi, `event_time` doğrulaması, DFO çakışma çözümü | **Yeni Onay Gerekli** |
| **P2** | `M03-DATA-05` | `EQ-P1/P2` (Ulusal) | **AFAD + USGS** ulusal deprem kataloğu (`ISC` hariç açık alt küme) | Açık / Public Domain | `25–60 MiB` | KAFZ/DAFZ/Ege ulusal artçı dizileri + bulut/Kaggle uyumlu temiz lisans | Tekilleştirme, büyüklük tipi ayrımı, `as_of_eligible` etiketi, `0` ISC sızıntısı | **Yeni Onay Gerekli** |
| **P2** | `M03-DATA-06` | `MET`, `WF` (As-Of NWP) | Prospektif **GFS / ECMWF Open Data** günlük as-of yakalama (`forecast_initialized_at` mühürlü) | NOAA / ECMWF `CC-BY-4.0` | `~5 MiB/gün` (sınırlı günlük kota) | Gerçek as-of operasyonel NWP doğrulama arşivi oluşturur | `forecast_initialized_at < valid_time`, sıfır geriye dönük sızıntı | **Yeni Onay Gerekli** |
| **P2** | `M03-DATA-07` | `TS-P1/P2` | **IOC Sea Level Station Monitoring** tarihsel mareograf serileri (Ege/Akdeniz) | Açık Akademik | `< 15 MiB` | `n=3` gözlem sınırını aşarak çoklu mareograf varış/polarite doğrulaması | UTC zaman senkronizasyonu, gelgit ayrıştırma (de-tiding), birim & datum kaydı | **Yeni Onay Gerekli** |
| **P3 (Kısıtlı)** | `M03-DATA-08` | `FL-P3`, `LS`, `AV`, `WF`, `TS-P3` | Kurumsal kaynaklar: **DSİ AGİ**, **AFAD/MTA Heyelan & Çığ**, **OGM Yangın**, **HGM/SHOD DTM & Kıyı Batimetri** | **Kısıtlı / Kurumsal İzin Zorunlu** | Protokole bağlı | Ulusal denetimli ML ve fiziksel su basması engellerini kalıcı olarak kaldırır | Yazılı veri kullanım izni, lisans kaydı, kişisel veri/gizlilik temizliği | **Kurumsal İzin + Kullanıcı Onayı** |
