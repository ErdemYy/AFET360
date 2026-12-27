# AFET360 — Çığ Maruziyet Araştırması Salt Okunur API Sözleşmesi (`AVALANCHE_EXPOSURE_API_CONTRACT`)

**Tarih:** 27 Aralık 2026 · **Yöntem:** `av7.exposure_research.v1` · **Ön Ek:** `/api/v1/avalanche/exposure`  
**Toplam Çığ OpenAPI GET Endpoint Sayısı:** **`122`** (`107` önceki AV-0–AV-6R sözleşmesi korundu + `15` yeni AV-7 endpoint'i)

## 1. Güvenlik ve Salt Okunur Sınırlar

- Tüm `122` endpoint yalnızca `GET` metodunu kabul eder; veritabanına yazma veya arka plan indirme yoktur.
- `afet360_app` rolü `av_0008_exposure_research` altındaki 12 yeni tabloda yalnızca `SELECT` yetkisine sahiptir.
- Sınırlı sayfalama (`limit` `1..200`, `offset >= 0`), sınırlı `bbox` doğrulaması (`HTTP 422`), `5000ms` sorgu zaman aşımı ve veritabanı kesintisinde `HTTP 503` zorunludur.

## 2. Yeni AV-7 Endpoint Envanteri (`15` GET)

| # | Yol | Kapsam |
| --- | --- | --- |
| 1 | `GET /api/v1/avalanche/exposure/overview` | Faz özeti, kalıcı kayıt sayıları ve değişmez bilimsel statüler |
| 2 | `GET /api/v1/avalanche/exposure/sources` | Kaynak fizibilite, ODbL/CC-BY-4.0 lisans ve revizyon sicili |
| 3 | `GET /api/v1/avalanche/exposure/coverage` | Üç ayrı ulusal kapsam oranı (`14,48%` / `0,0886%` / `0,1718%`) |
| 4 | `GET /api/v1/avalanche/exposure/buildings` | Kesişen benzersiz binalar (`pilot_id`, `scenario_id`, `building_category`, `bbox`) |
| 5 | `GET /api/v1/avalanche/exposure/settlements` | Yerleşim noktası ve yerleşim poligonu kesişimleri (`bbox`) |
| 6 | `GET /api/v1/avalanche/exposure/roads` | Metrik yol kesişimleri ve yüzey/tünel ayrımı (`transport_category`, `bbox`) |
| 7 | `GET /api/v1/avalanche/exposure/infrastructure` | Kamuya açık kritik altyapı kesişimleri (`infra_category`, `bbox`) |
| 8 | `GET /api/v1/avalanche/exposure/population` | Kütle-korunumlu WorldPop 2020 yerleşik nüfus tahminleri (`ESTIMATED_RESIDENT_POPULATION_WITHIN_RESEARCH_ENVELOPE`) |
| 9 | `GET /api/v1/avalanche/exposure/scenarios` | 4 tarafsız AV-6R senaryosu (`scenarios_summed_together=false`) |
| 10 | `GET /api/v1/avalanche/exposure/scenario-comparison` | 4 senaryonun tam iç vs sınır-sansürlü karşılaştırması |
| 11 | `GET /api/v1/avalanche/exposure/pilot-summaries` | 6 pilot bölge envanter ve maruziyet özetleri |
| 12 | `GET /api/v1/avalanche/exposure/province-summaries` | 81 il maruziyet durumu (`9` değerlendirilen / `72` `INSUFFICIENT_TERRAIN_SUPPORT`) |
| 13 | `GET /api/v1/avalanche/exposure/data-quality` | Karantina, çift sayım koruması ve kapsam kalite metrikleri |
| 14 | `GET /api/v1/avalanche/exposure/limitations` | Değişmez bilimsel ve veri tamlığı sınırlamaları |
| 15 | `GET /api/v1/avalanche/exposure/map-layers` | Salt okunur maruziyet harita katmanı meta verisi (`is_official_evacuation_zone=false`) |
