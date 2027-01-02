# AFET360 — MODEL-03E: 81 İl Ulusal Heyelan Veri Kapsam Matrisi

- **Tarih:** 2 Ocak 2027
- **Uygulama Modülü:** [landslide_national_readiness.py](file:///C:/Users/Erdem/Documents/AFET360-Model-02/scripts/afet360_training/landslide_national_readiness.py) (`compute_national_landslide_coverage`)
- **Ulusal Yeterlilik Kararı:** **`national_81_province_landslide_readiness = False`** *(76/81 tam + 5/81 kısmi 30 m DSM DEM kapsamı eğitim verisi yeterliliği anlamına gelmez; DSM ≠ çıplak zemin DTM)*

---

## 1. 81 İl Bazında Katman Kapsam Özeti

| Veri Katmanı | Kapsanan İl | Gerçek Durum ve Sınır |
| --- | :---: | --- |
| Copernicus DEM GLO-30 (`114/118` pafta) | `76` tam + `5` kısmi (`Artvin, Hakkari, Kırklareli, Van, Ardahan`) | **`30 m` DSM** (orman/bina kanopili; çıplak zemin DTM değildir) |
| Yamaç Birimi + Eğim / Bakı / Yükselti / Eğrilik / TWI | `1 / 81` *(Rize pilotu tam; Muğla/sel/çığ pilotları kısmi)* | Ulusal yamaç birimi bölütlemesi henüz üretilmedi |
| Toprak Özellikleri (ISRIC SoilGrids 2.0 `250 m`) | `1 / 81` *(yalnız Rize; `%79,77` doluluk)* | `80 / 81` ilde henüz edinilmedi |
| Jeoloji ve Litoloji (MTA) | **`0 / 81`** | **Kısıtlı — MTA kurumsal izni zorunlu** |
| Arazi Örtüsü (ESA WorldCover) | `81 / 81` *(ortak ulusal katman)* | Mevcut (açık lisans) |
| Akarsu ve Drenaj Ağı (HydroRIVERS / HydroBASINS L6) | `81 / 81` | Mevcut (`49.900` kol, `239` L6 havza) |
| Tarihsel Yağış (Aylık ERA5-Land / Günlük ERA5) | `81 / 81` aylık · `0 / 81` tam günlük | Günlük ERA5 `105/105` PowerShell `run-loop` devam ediyor |
| Bağımsız Heyelan Olayları | **`1 / 81`** *(Rize: `3` epizot, `%94,3` tek epizot)* | `80 / 81` ilde `0` doğrulanmış heyelan etiketi |
| Doğrulanmış Negatif Etiket | **`0 / 81`** | Tüm illerde `negative_label_count = 0` |
| **Modelleme Yeterlilik Düzeyi** | **`1` `PILOT_PU_RESEARCH_ONLY` (Rize `53`), `80` `NOT_READY_NO_LABELS`** | **Ulusal heyelan modeli için veri yetersizdir** |
