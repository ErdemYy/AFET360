# AFET360 — FL-2 Veri Kalitesi ve Doğrulama Raporu

**Tarih:** 14 Aralık 2026  
**Modül:** `FloodEventValidator` (`apps/api/afet360_api/flood/event_ingestion.py`) · Tablo: `flood.flood_event_quality_checks`

---

## 1. 10 Zorunlu Veri Kalite Kuralı

| Kural Kodu | Denetlenen Koşul | Hata Şiddeti | Engelleme |
| --- | --- | --- | --- |
| `Q01_SOURCE_ID_PRESENT` | `source_id` dolu ve `flood_data_sources` sicilinde kayıtlı mı? | `ERROR` | Evet (`REJECTED`) |
| `Q02_EVENT_TIME_PLAUSIBLE` | `start_time`/`end_time` 1900 ile bugünün UTC zamanı arasında mı (veya `NULL`)? | `ERROR` | Evet (`REJECTED`) |
| `Q03_END_TIME_AFTER_START` | `end_time >= start_time` (her ikisi de varsa) | `ERROR` | Evet (`REJECTED`) |
| `Q04_GEOMETRY_VALID` | Geometri varsa `ST_IsValid` / `shapely.is_valid` geçerli mi? | `ERROR` | Evet (`REJECTED`) |
| `Q05_SRID_4326` | Geometri koordinatları WGS84 (`[-180,180] x [-90,90]`) SRID 4326 aralığında mı? | `ERROR` | Evet (`REJECTED`) |
| `Q06_GEO_RELATION_VERIFIABLE` | İl kodu (`01`–`81`), havza kodu veya geçerli geometri referansı var mı? | `WARNING` | Hayır (`NEEDS_REVIEW`) |
| `Q07_SOURCE_LICENSE_DEFINED` | Kaynak lisansı tanımlı mı (`UNVERIFIED_LICENSE` değil mi)? | `WARNING` | Hayır (`NEEDS_REVIEW`) |
| `Q08_IMPACT_NULL_SEMANTICS` | Etki metriklerinde doğrulanmamış `0` yerine `NULL` kullanılıyor mu? | `ERROR` | Evet (`REJECTED`) |
| `Q09_DEDUP_CHECK_PERFORMED` | Mükerrerlik karşılaştırması yürütüldü mü? | `WARNING` | Hayır |
| `Q10_CROSS_SOURCE_CONFLICT_CHECK` | Kaynaklar arası çelişki var mı? | `WARNING` | Çelişkide `CONFLICTING` |

---

## 2. Doğrulama Statüleri ve Bilimsel Dürüstlük

- **Statüler:** `UNVERIFIED`, `SOURCE_VERIFIED`, `CROSS_SOURCE_VERIFIED`, `CONFLICTING`, `REJECTED`, `NEEDS_REVIEW`.
- Bir kaydın katalogda bulunması tam doğrulanmış olduğu anlamına gelmez; her API yanıtı `verification_status`, `time_precision` ve `spatial_precision` alanlarını açıkça döndürür.
- **Gerçek Olay Sayısı:** `0` (`NOT_ACQUIRED`). Sentetik test kayıtları (`is_synthetic=true, is_production=false`) gerçek veri kalitesi istatistiklerine dahil edilmez.
