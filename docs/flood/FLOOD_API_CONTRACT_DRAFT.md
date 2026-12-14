# AFET360 — Sel ve Taşkın API Sözleşme Taslağı (`/api/v1/flood/*`)

**Sürüm:** 1.0 (Phase FL-0 — Taslak Sözleşme; FL-0'da hiçbir uç nokta uygulanmamıştır)  
**Tarih:** 12 Aralık 2026  
**Temel Ad Alanı:** `/api/v1/flood/` (tüm uç noktalar salt okunur `GET`; harici canlı çağrı yapmaz)

---

## 1. Ortak Yanıt Zarfı ve Bilimsel Metadata Zorunluluğu

Her `/api/v1/flood/*` yanıtı aşağıdaki zorunlu bilimsel metadata başlığını içerir:

```json
{
  "module": "flood",
  "api_version": "1.0",
  "capability_state": "AVAILABLE | PARTIAL | NOT_AVAILABLE | INSUFFICIENT_DATA",
  "output_class": "HISTORICAL_OBSERVATION | SUSCEPTIBILITY | RETROSPECTIVE_REANALYSIS | PROBABILISTIC_FORECAST | HYPOTHETICAL_SIMULATION",
  "is_official_warning": false,
  "data_freshness": {
    "latest_observed_at": "2026-12-12T00:00:00Z",
    "retrieved_at": "2026-12-12T06:00:00Z",
    "freshness_status": "FRESH | STALE | ARCHIVE_STATIC | UNKNOWN"
  },
  "provenance": {
    "source_ids": ["..."],
    "revision_ids": ["..."],
    "as_of_eligible": false
  },
  "limitations": ["..."],
  "data": {}
}
```

---

## 2. Önerilen Uç Nokta Kataloğu (FL-8'de Kademeli Aktivasyon)

| Uç Nokta | Amaç | Zorunlu Filtre / Sınırlar | İlk Aktivasyon Fazı |
| --- | --- | --- | --- |
| `GET /api/v1/flood/capabilities` | Tüm alt yeteneklerin, pilot/ulusal kapsamın ve kısıtların fail-closed durumu | Yok | FL-8 |
| `GET /api/v1/flood/overview` | Türkiye 25 havza & 81 il özet istatistikleri, tazelik ve kaynak durumu | `scope=national\|pilot` | FL-8 |
| `GET /api/v1/flood/basins` | 25 nehir havzası listesi ve özet metrikler | `bbox`, `province_code`, `limit<=50` | FL-8 |
| `GET /api/v1/flood/catchments` | Alt havza / su toplama alanı sorgusu | `basin_code` veya `bbox` (alan sınırı zorunlu), `limit<=200` | FL-8 |
| `GET /api/v1/flood/river-network` | Akarsu kolları GeoJSON / MVT referansı | `basin_code`, `min_strahler`, `bbox` | FL-8 |
| `GET /api/v1/flood/tiles/{layer}/{z}/{x}/{y}.mvt` | PostGIS MVT vektör karoları (`basins`, `catchments`, `rivers`, `events`) | `z` izinli aralıkta | FL-8 |
| `GET /api/v1/flood/tiles/{layer}/tilejson.json` | MapLibre uyumlu TileJSON 3.0 manifesti | İzinli katman listesi | FL-8 |
| `GET /api/v1/flood/historical-events` | Doğrulanmış tarihsel taşkın olay kataloğu | `start`, `end`, `basin_code`, `province_code`, `category`, `limit<=200` | FL-8 |
| `GET /api/v1/flood/observation-coverage` | Uydu/istasyon kapsama ve `UNKNOWN`/`INSUFFICIENT_COVERAGE` kaydı | `event_id` veya `basin_code` + tarih | FL-8 |
| `GET /api/v1/flood/meteorology` | Havza/alt-havza yağış, API, toprak nemi, kar erimesi serileri | `subbasin_id`, `start`, `end` (`<=366` gün) | FL-8 |
| `GET /api/v1/flood/discharge` | İstasyon / sanal düğüm debi serisi ve dönüş periyodu eşikleri | `station_uid`, `start`, `end`, `origin` | FL-8 |
| `GET /api/v1/flood/flood-extent` | Olay bazlı gözlenmiş uydu taşkın yayılımı ve COG karo/örnekleme URI'si | `event_id` | FL-8 |
| `GET /api/v1/flood/susceptibility` | Duyarlılık katmanı özeti, özellik önemleri ve belirsizlik bandı | `basin_code` / `catchment_id` | FL-8 |
| `GET /api/v1/flood/forecasts` | Yalnız doğrulanmış havza ve ufuklarda topluluk öngörüsü (aksi halde `NOT_AVAILABLE`) | `station_uid` / `basin_code`, `horizon_hours` | FL-8 (FL-6/7 geçerse) |
| `GET /api/v1/flood/scenarios` | Seçili pilot kesitlerde açıkça `HYPOTHETICAL_SIMULATION` etiketli 2B senaryolar | `pilot_id`, `scenario_id` | FL-8 (koşullu) |
| `GET /api/v1/flood/uncertainty` | Ürün bazlı 6 bileşenli belirsizlik ve kalibrasyon özeti | `product_id` veya `model_uid` | FL-8 |
| `GET /api/v1/flood/evaluation` | Havza-blok CV, zamansal holdout, metrikler ve bootstrap GA'ları | `model_uid`, `task_type` | FL-8 |
| `GET /api/v1/flood/sources` | Canlı bilimsel veri kaynak sicili ve doğrulama statüleri | `status`, `category` | FL-8 |
| `GET /api/v1/flood/methodology` | Sürüm, hipotezler, bilimsel sınırlar ve tekrarlanabilirlik özeti | Yok | FL-8 |
| `GET /api/v1/flood/raster/sample` | COG üzerinden nokta örnekleme (`hand`, `twi`, `susceptibility`, `extent`) | `lat`, `lon`, `layer` (Türkiye bbox zorunlu) | FL-8 |

---

## 3. Hata ve Güvenlik Sözleşmesi

- Standart hata şeması: `{"error_code": "...", "message": "...", "details": {}, "request_id": "..."}`.
- Geçersiz koordinat, aşırı büyük `bbox`, izinli olmayan katman adı veya doğrulanmamış model talebi `400/422` veya `capability_state: "NOT_AVAILABLE"` ile **fail-closed** döner.
- Tüm öngörü/simülasyon yanıtları `is_official_warning: false` sabitini taşır.
