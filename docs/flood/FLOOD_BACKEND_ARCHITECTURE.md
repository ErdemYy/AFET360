# AFET360 — Sel ve Taşkın Backend Mimarisi (`afet360_api.flood`)

**Sürüm:** 1.0 (Phase FL-0 — Tasarım Sözleşmesi; FL-0'da canlı endpoint uygulanmaz)  
**Tarih:** 12 Aralık 2026  
**Platform Mimarisi:** FastAPI Modüler Monolit + Bağımsız PostgreSQL İş Kuyruğu İşçileri (ADR 0001, ADR 0008)

---

## 1. Modüler Monolit İçinde Paket Ayrımı

Sel ve taşkın modülü mevcut `apps/api/afet360_api/` paketinin altında izole **`afet360_api.flood`** ad alanında (namespace) geliştirilecektir. Mevcut `science`, `operational` ve `terrain` paketlerinin çekirdek sözleşmelerini tüketir ancak mevcut modülleri değiştirmez.

```text
apps/api/afet360_api/flood/
├── __init__.py
├── contracts/          # Pydantic v2 veri sözleşmeleri, enum'lar (output_class, observation_status, capability_state)
├── sources/            # Kaynak sicili okuyucu ve sağlayıcı adaptör arayüzleri (CDS, EWDS, Open-Meteo, CDSE, MPC)
├── acquisition/        # Metadata-first, STAC COG pencere okuma, byte-range, checkpoint ve hard-cap runner
├── catalog/            # Tarihsel taşkın olay kataloğu, çok kaynaklı tekilleştirme ve güven puanlama
├── geography/          # 81 il ↔ 25 havza crosswalk, çoklu CRS (EPSG:4326 / 3035 / 32635..32638) yardımcıları
├── basins/             # HydroBASINS / SYGM havza, alt havza, catchment ve memba-mansap topoloji sorguları
├── meteorology/        # ERA5-Land, GPM IMERG, GFS öncül yağış (API) ve toprak nemi zaman serisi servisleri
├── hydrology/          # GloFAS v4 debi, AGİ/GRDC istasyon serileri, dönüş periyodu (GEV/GPD) ve GR4J/HBV
├── remote_sensing/     # GFM, CEMS Rapid Mapping, JRC GSW, Sentinel-1/2 taşkın yayılımı ve exclusion maskeleri
├── terrain/            # HAND, TWI, akış birikimi, eğim, drenaj yoğunluğu (30 m GLO-30 / 90 m MERIT Hydro)
├── features/           # Havza ve piksel düzeyinde train-only sızıntısız özellik çıkarımı
├── labels/             # 9 hedef değişken ve 6 gözlem statüsü (OBSERVED_POSITIVE/NEGATIVE/UNKNOWN/...) üretimi
├── susceptibility/     # Duyarlılık tarama ve ML modelleri (HAND baseline, Logistic, GAM, RF, LightGBM)
├── forecasting/        # Debi öngörüsü, topluluk işleme, kalıcılık/klimatoloji kıyaslaması (FL-6)
├── hydraulics/         # Yalnız seçili pilot kesitler için koşullu 2B senaryo adaptörü (SIMULATED)
├── uncertainty/        # 6 belirsizlik kaynağı ayrıştırması, Platt/Isotonic kalibrasyon, OOD bayrakları
├── evaluation/         # Havza-blok CV, zamansal/olay holdout, PR-AUC, IoU, KGE, NSE, CRPS, bootstrap
├── provenance/         # SHA-256 manifest, SourceRevision & ProvenanceRecord bağlayıcıları
├── repositories/       # Salt okunur/yazma PostGIS SQLAlchemy + GeoAlchemy2/PostGIS sorgu katmanı
├── services/           # İş mantığı orkestrasyonu ve fail-closed yetenek (capability) kapıları
├── routers/            # FastAPI `/api/v1/flood/*` uç noktaları (FL-8'de kademeli etkinleştirilir)
└── quality/            # Şema, zamansal bütünlük, CRS, sızıntı ve veri tazeliği denetimleri
```

---

## 2. Temel Mimari İlkeler

1. **Fail-Closed Yetenek Kapısı (Capability Gating):** Henüz veri edinilmemiş, kalibre edilmemiş veya doğrulanmamış bilimsel yetenekler sahte/uydurma yanıt döndürmez; deterministik `NOT_AVAILABLE` veya `INSUFFICIENT_DATA` statüsü ile kapalı başarısız olur (`HTTP 200` capability payload veya `HTTP 503`/`422` açık hata sözleşmesi).
2. **Salt Okunur API + İzole İşçi Ayrımı:** Web/API katmanı (`afet360_app` DB rolü) harici ağ isteği yapmaz ve büyük bilimsel hesaplama çalıştırmaz; tüm edinim ve bilimsel işlem CLI/worker süreçlerinde (otomatik toplama varsayılan `DISABLED`) yürütülür.
3. **Raster ve Vektör Karo Stratejisi:**
   - **Vektör Karolar (MVT / TileJSON):** PostGIS `ST_AsMVT` ile 25 havza, alt havza, akarsu ağı ve tarihsel olay poligonları; yakınlaştırma düzeyine göre geometri sadeleştirme (`ST_SimplifyVW`) ve sıkı bbox/limit sınırları.
   - **Raster Erişimi (COG):** 30 m DEM, HAND, duyarlılık ve SAR taşkın katmanları PostgreSQL içine gömülmez; yerel/nesne depolamadaki **Cloud Optimized GeoTIFF (COG)** dosyalarından pencere-okuma ve önbellekli karo/nokta örnekleme servisi ile sunulur.
4. **Önbellek ve Sorgu Güvenliği:** Tüm liste uç noktalarında zorunlu sayfalama (`limit <= 200`), sıkı `bbox` alan sınırı, zaman aralığı üst sınırı, ETag/Cache-Control başlıkları ve sorgu zaman aşımı (`statement_timeout`) uygulanır.
