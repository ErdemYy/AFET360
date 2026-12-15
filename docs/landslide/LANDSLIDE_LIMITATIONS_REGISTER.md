# AFET360 — Heyelan Modülü Sınırlamalar ve Risk Kaydı (LS-0)

**Tarih:** 15 Aralık 2026

| Kimlik | Kategori | Sınırlama / Engel | Etki | LS-0 Önlemi / Fail-Closed Kuralı |
| --- | --- | --- | --- | --- |
| `LS-LIM-01` | Lisans | **MTA Türkiye Heyelan Envanteri ve Jeoloji Veri Tabanı** açık lisanslı değildir (`PURCHASE_REQUIRED` / yazılı izin) | Ulusal 81 il doğrulanmış envanter ve 1:100k/1:25k litoloji engelli | Fail-closed; izinsiz WMS/WFS extraction veya scraping yasak |
| `LS-LIM-02` | Lisans / TLS | **AFAD TABB/ARAS/İRAP** yeniden dağıtım lisansı belirsiz (`LICENSE_REVIEW_REQUIRED`); Python TLS güven zinciri hatası sürer | Ulusal kurumsal olay kataloğu kapalı | Fail-closed; TLS doğrulaması asla kapatılmaz |
| `LS-LIM-03` | Lisans | **MGM MEVBİS** ücretli/protokol tabanlı (`PURCHASE_REQUIRED`) | Yüksek çözünürlüklü istasyon yağışı kapalı | Alternatif ERA5-Land / GPM IMERG (kaba çözünürlük sınırı belgeli) |
| `LS-LIM-04` | Kapsama | **Copernicus EGMS Türkiye'yi kapsamaz** (`NO_TURKEY_COVERAGE`) | Hazır pan-Avrupa InSAR ürünü kullanılamaz | Ulusal kaynak listesinden dışlandı; bağımsız Sentinel-1 InSAR ileride değerlendirilir |
| `LS-LIM-05` | Envanter Kalitesi | Tarihsiz poligonlar (MTA) ile tarihli olay kayıtları farklıdır; açık kataloglar (NASA COOLR) medya/konum yanlıdır | Zamansal tehlike ve ulusal genelleme sınırlı | `occurrence_date_precision=UNKNOWN` iken tarih `NULL` zorunlu; COOLR ulusal ikame sayılmaz |
| `LS-LIM-06` | Arazi / DSM | **Copernicus DEM GLO-30 bir DSM'dir** (çıplak arazi DTM'si değil) | Orman kanopisi ve binalar yerel eğim/eğrilik hatası üretir | Tüm arazi çıktılarında DSM uyarısı zorunlu |
| `LS-LIM-07` | Geoteknik | Ulusal ölçekte doğrulanmış $c', \phi'$, yeraltı suyu ve toprak kalınlığı verisi yoktur | Ulusal Newmark / TRIGRS / $F_s$ uygulanamaz | Fiziksel modeller ulusal ölçekte kapsam dışı; SoilGrids geoteknik yerine geçmez |
| `LS-LIM-08` | Etiketleme | Envanter boşluğu negatif gözlem değildir | Pseudo-absence gerçek negatif gibi kullanılırsa model yanılır | `is_negative_observation=False`, `negative_label_count=0` |
| `LS-LIM-09` | Modelleme | LS-0'da eğitilmiş model, tahmin ve resmî uyarı yoktur | Operasyonel karar desteği sağlanamaz | `MODEL_NOT_TRAINED`, `forecast_active=False`, `official_warning=False` |
| `LS-LIM-10` | Altyapı / Migration | Flood PR #10–#12 Alembic `0011`..`0014` revizyonlarını kullanmaktadır | Paralel dallar `main`'e birleşirken çoklu head (multiple heads) oluşur | LS-1 benzersiz `ls_0001_landslide_foundation` kimliği kullanır; birleşimde `alembic merge heads` uygulanır |
| `LS-LIM-12` | Lisans (Zenodo) | Kahramanmaraş 2023 envanteri (`18532071`, `17662343`) Zenodo API'de `license: null` döndürür | Eş-sismik pilot envanteri otomatik üretime alınamaz | Fail-closed `LICENSE_REVIEW_REQUIRED` (`production_ingestion_eligible=false`) |
| `LS-LIM-11` | Çalışma Ortamı | Yerel Docker Desktop daemon kapalıdır (otomatik başlatılmaz) | Canlı yerel PostGIS DB testleri bu oturumda çalıştırılmadı | Birim/API/güvenlik testleri çalıştırıldı; DB entegrasyonu CI üzerinde doğrulanır |
