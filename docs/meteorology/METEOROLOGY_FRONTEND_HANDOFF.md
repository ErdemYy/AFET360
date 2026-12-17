# AFET360 Meteoroloji — MET-FE Frontend (Codex) Kapsamlı Devir Sözleşmesi

**Hazırlayan:** Antigravity (Backend & Bilimsel Veri Mühendisliği)  
**Hedef Ajan:** Codex (UI/UX Tasarımı, Frontend Geliştirme, 3D/Harita, Görsel Denetim)  
**Backend Referansı:** `met_0009_verification` (140 salt okunur `GET` endpoint)  
**Frontend Değişikliği:** Bu fazda `apps/web/` altında **0 dosya değiştirilmiştir**.

## MET-FE-01 doğrulanmış frontend devri

Frontend yol ve sorgu doğruluk kaynağı PR #29 başlangıç checkpoint’i üzerinden çalışan FastAPI `/openapi.json` çıktısıdır. 140 meteoroloji GET doğrulandı. Rotalar, yanıt tipleri, sayfalama, NULL ve erişilememe davranışı eşleştirildi. [API parite matrisi](../reports/MET_FE_01_API_PARITY_MATRIX.md)

Proje sahibi `c3b22db7fc424b18954697021dc8a388fdcbd482` commit’indeki 12 ekranı görsel olarak kabul etti. Görsel durum `USER_VISUAL_ACCEPTED`, bilimsel ve teknik durum `REVIEW_REQUIRED_WITH_LIMITATIONS`. [Taslak PR #30](https://github.com/ErdemYy/AFET360/pull/30) · [Full CI 49997265104](https://github.com/ErdemYy/AFET360/actions/runs/49997265104) (SUCCESS, 19/19). Meteoroloji sonraki modüller için [bağlayıcı ortak tasarım referanslarından](../FRONTEND_DESIGN_SYSTEM.md) biridir. Yerel FastAPI erişildi. Dolu PostGIS, rüzgâr gülü dağılım sözleşmesi ve diğer açık konular matriste izlenir. Model eğitimi ve veri edinimi başlatılmadı. [Frontend raporu](../reports/MET_FE_01_FRONTEND_REPORT.md)

## 1. Zorunlu Bilimsel Dürüstlük ve UI Korumaları

Codex tarafından tasarlanacak tüm Meteoroloji arayüzleri aşağıdaki değişmez kuralları görünür biçimde uygulamalıdır:
1. **Resmî Uyarı Değildir Bandı:** Her Meteoroloji sayfasında `official_warning = false` ve `forecast_active = false` durumu açıkça gösterilir; MGM veya AFAD resmî afet uyarısı dili/renk kodu (ör. "Kırmızı Alarm", "Kesin Hortum Uyarısı") kullanılmaz.
2. **Boş Veritabanı (`CONNECTED_EMPTY`) ve `503` Dürüstlüğü:** Backend `CONNECTED_EMPTY` döndüğünde UI sahte/örnek sayı uydurmaz; dürüst boş durum (empty state) gösterir. `503` durumunda servis kesintisi uyarısı verir.
3. **Kalibrasyon & ML Sınırı:** Ham ensemble aşım oranı (`raw_exceedance_fraction`) asla "kalibre edilmiş olasılık" olarak etiketlenmez (`NOT_CALIBRATED`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`).
4. **Tarihsel Arşiv vs Strict As-Of Ayrımı:** `strict_as_of_eligible = false` kayıtları "Canlı/Karar-Zamanı Doğrulaması" yerine açıkça "Tarihsel Arşiv Araştırma Doğrulaması" etiketiyle sunulur.
5. **Negatif Etiket ve Fiziksel Afet Sınırı:** `negative_label_count = 0` ve MGM/AFAD/ESWD afet envanteri eksikliği gizlenmez.

## 2. Önerilen 12 Sayfalık MET-FE Rota Haritası ve API Eşleşmesi

| # | Önerilen Rota (`apps/web`) | Amaç | Tüketilecek Backend Endpoint'leri (`/api/v1/meteorology/...`) |
|---|----------------------------|------|-------------------------------------------------------------|
| 1 | `/meteorology` | Ulusal Meteoroloji Araştırma Özeti & Bilimsel Durum Panosu | `/overview`, `/sources`, `/variables`, `/verification/overview`, `/verification/limitations` |
| 2 | `/meteorology/stations` | 59 GHCN-Daily & 7 ISD İstasyon Haritası, Kapsam & Kalite | `/stations`, `/stations/{id}`, `/stations/{id}/observations`, `/stations/quality` |
| 3 | `/meteorology/climatology` | 1991–2020 Referans Klimatoloji & ERA5 Durum Panosu (`baseline_frozen=false`) | `/climatology/overview`, `/climatology/stations`, `/climatology/era5-status` |
| 4 | `/meteorology/temperature` | Sıcaklık Aşırılıkları, Sıcak/Soğuk Hava Dalgaları & Anomaliler | `/temperature/overview`, `/temperature/extremes`, `/temperature/heatwaves`, `/temperature/coldwaves` |
| 5 | `/meteorology/precipitation-wind` | Çok Süreli Yağış (Rx1day/Rx5day/CDD) & Rüzgâr/Hamle Analizi | `/precipitation/overview`, `/precipitation/extremes`, `/wind/overview`, `/wind/gusts` |
| 6 | `/meteorology/convective` | Konvektif Ortamlar (CAPE/CIN, AGL Shear, SRH, Donma Seviyesi, 4 Vaka) | `/convective/overview`, `/convective/profiles`, `/convective/shear`, `/convective/srh`, `/convective/freezing-level` |
| 7 | `/meteorology/winter-hazards` | Kar Derinliği (SNWD), Sis/Görüş, Tipi Kanıtı & Donan Yağmur | `/winter/overview`, `/winter/snow`, `/winter/fog`, `/winter/blizzard`, `/winter/freezing-rain` |
| 8 | `/meteorology/dust` | Atmosferik Mineral Toz (ISD Gözlemleri & CAMS Metadata Sınırı) | `/dust/overview`, `/dust/observations`, `/dust/sources`, `/dust/limitations` |
| 9 | `/meteorology/forecasts` | NWP & Ensemble Araştırma Akışları (GFS, GEFS, ECMWF, Strict As-Of) | `/forecasts/overview`, `/forecasts/runs`, `/forecasts/ensemble`, `/forecasts/exceedance`, `/forecasts/readiness` |
| 10 | `/meteorology/verification` | MET-9 Tarihsel Tahmin Doğrulaması (Deterministik, Kategorik, Persistence) | `/verification/studies`, `/verification/deterministic`, `/verification/categorical`, `/verification/baselines` |
| 11 | `/meteorology/ensemble-skill` | MET-9 Ensemble Becerisi (CRPS, Fair CRPS, Brier, Reliability, Rank, Spread–Skill) | `/verification/ensemble`, `/verification/crps`, `/verification/brier`, `/verification/reliability`, `/verification/rank-histogram`, `/verification/spread-skill` |
| 12 | `/meteorology/readiness` | Kalibrasyon Hazırlığı, Veri Kapsamı, Kalite & Çapraz Afet Devirleri | `/verification/calibration-readiness`, `/verification/coverage`, `/verification/quality`, `/events` |

## 3. OpenAPI ve TypeScript Tip Üretimi

- Tüm 140 endpoint FastAPI `/openapi.json` şemasında kayıtlıdır; Codex frontend tiplerini doğrudan OpenAPI şemasından üretebilir.
- Sayfalanmış tüm liste yanıtları ortak `PaginatedDbResponse` (`database_status`, `total_count`, `limit`, `offset`, `next_offset`, `items`) sözleşmesini izler.
