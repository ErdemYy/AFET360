# AFET360 — MET-8 Sayısal Hava Tahmini (NWP) ve Ensemble Araştırma Planı

**Tarih:** 2026-12-16 | **Durum:** `PROPOSED_NOT_APPROVED` *(Kullanıcı açık başlangıç onayı olmadan uygulama başlatılmaz)*

## 1. Aday NWP ve Ensemble Kaynak Fizibilitesi

| Kaynak | Model Kimliği / Çözünürlük | Başlatma / Yayın Kanıtı (`as-of`) | Ensemble Üye | Arşiv & Lisans | Türkiye BBOX & Boyut |
|---|---|---|---|---|---|
| **NOAA GFS 0.25° (AWS Open Data)** | Deterministik GFS v16, `0.25°` (~25 km) | 00/06/12/18Z; S3 nesne `Last-Modified` yayın zamanı kanıtlı (WF-4A'da doğrulandı) | 1 (det.) | 2021+ tam arşiv; Public Domain | HTTP Byte-Range (`.idx`), ~10–15 MiB/gün |
| **NOAA GEFS 0.25° / 0.5° (AWS Open Data)** | GEFS v12, `0.25°` (yüzey) / `0.5°` (basınç) | 00/06/12/18Z; S3 `Last-Modified` kanıtlı | 30 pert. + 1 kontrol = **31 üye** | 2020-09+ tam arşiv; Public Domain | HTTP Byte-Range, kontrollü alt-küme |
| **ECMWF IFS Open Data** | IFS HRES, `0.25°` (~25 km) | 00/06/12/18Z; sunucu `Last-Modified` | 1 (det.) | Son birkaç gün (kısa pencere); CC BY 4.0 | TLS doğrulaması kapatılmadan `ecmwf-opendata` / AWS mirror erişimi test edilmeli |
| **ECMWF ENS Open Data** | IFS ENS, `0.25°` | 00/06/12/18Z; sunucu `Last-Modified` | 50 pert. + 1 kontrol = **51 üye** | Son birkaç gün; CC BY 4.0 | Aynı TLS/mirror fizibilitesi |
| **Open-Meteo Single Runs API** | Tek model koşusu (`run=YYYY-MM-DDTHH:00`) | Açık `run` init zamanı; `issue_time` ayrıca doğrulanmalı | Modele bağlı | 2022+ sınırlı model; CC BY 4.0 | Nokta sorgu; Historical Forecast `best_match`'ten kesin ayrık! |
| **Open-Meteo Previous Runs API** | Sabit lead-time (`1..7 gün`) | Lead-time offset kanıtlı; tek ham yayın zamanı belirsiz | Deterministik | 2024+; CC BY 4.0 | Nokta sorgu; skill/tutarlılık araştırması |
| **Mevcut WF-4A GFS Arşivi** | GFS `0.25°` Muğla `990/990` gün (`f012/30/54/78`) | `strict_as_of=0` (WF-4A sınırı korunur) | 1 | Yerel Muğla altkümesi (yeniden kullanım `0 B`) | Yalnızca Muğla AOI |

## 2. Kritik Bilimsel ve Teknik Kapılar
1. **ECMWF Open Data TLS/Erişim Fizibilitesi:** TLS sertifika doğrulaması **asla kapatılmaz**. Resmi `data.ecmwf.int` yanında AWS/Azure Open Data ECMWF mirror'ları standart sistem CA zinciriyle test edilmelidir.
2. **Open-Meteo Ürün Ayrımı:** `Historical Forecast API` (`best_match` kesintisiz seri) != `Single Runs API` (tek koşu) != `Previous Runs API` (sabit lead). Strict `as-of` tekrar oynatma (`strict_as_of_eligible = true`) yalnızca doğrulanmış başlatma + yayın zamanı (`published_at_utc <= decision_time_utc`) kanıtıyla açılır.
3. **Önerilen MET-8 Smoke Bütçesi:** Deterministik (GFS 1 gün × 4 lead) + Ensemble (GEFS 1 koşu × 5–10 üye smoke, Türkiye bbox byte-range) toplam **$\le 50$ MiB** üst sınır, CPU-only, operasyonel tahmin hizmeti **kapalı** (`forecast_active = false`, `official_warning = false`).
