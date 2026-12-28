# AFET360 — FL-2 Ingestion ve Mükerrerlik Mimarisi Raporu

**Tarih:** 14 Aralık 2026  
**Modül:** `apps/api/afet360_api/flood/event_ingestion.py` · **CLI:** `scripts/flood_fl2_seed_sources.py`

---

## 1. Adapter Tabanlı Katmanlı Mimari

1. **`FloodEventSourceAdapter`:**
   - `CsvFloodEventAdapter`
   - `JsonFloodEventAdapter`
   - `GeoJsonFloodEventAdapter`
   - Tamamen yerel doğrulanmış girdilerle çalışır; harici toplu ağ indirimi yapmaz.
2. **`FloodEventNormalizer`:**
   - Deterministik `event_uid` (`tr-flood-<YYYYMMDD|unknown>-<hash10>`; sentetikte `tr-flood-syn-...`).
   - Zamanları UTC'ye normalize eder, eksik zamanları `NULL` + `UNKNOWN` korur.
   - Geçersiz geometrileri `shapely.make_valid` ile onarıp `transformation_history` içine işler; geometrisiz `EXACT_POLYGON` iddialarını otomatik olarak `ADMIN_AREA`/`UNKNOWN` düzeyine düşürür.
3. **`FloodEventValidator`:**
   - 10 zorunlu kalite kuralını (`Q01`–`Q10`) değerlendirir ve `VerificationStatus` üretir (`REJECTED`, `CONFLICTING`, `CROSS_SOURCE_VERIFIED`, `SOURCE_VERIFIED`, `NEEDS_REVIEW`).
4. **`FloodEventDeduplicator`:**
   - Çok etkenli puanlama (tarih yakınlığı, il/havza kesişimi, geometri kesişimi, olay türü, kaynak çapraz referansı).
   - `>3 gün` aralıklı olaylar `DISTINCT_EVENT`; `1–3 gün` aralıklı çok günlük fırtına olayları çapraz referans yoksa otomatik birleştirilmez, `MANUAL_REVIEW` kuyruğuna alınır.
   - Orijinal kaynak kayıtları (`flood_event_source_records`) asla silinmez.
5. **`FloodEventIngestionService`:**
   - Tek PostgreSQL transaction (`with engine.begin()`) ve `ON CONFLICT DO UPDATE` ile tam idempotent aktarım.
   - Gerçek PostGIS `ST_Intersects` (il & HydroBASINS L6) ve `ST_DWithin(..., 500 m)` (HydroRIVERS) yalnızca `spatial_precision IN ('EXACT_POLYGON', 'EXACT_POINT')` iken çalıştırılır; `ADMIN_AREA` kayıtları yalnızca doğrulanmış `province_code` üzerinden bağlanır.
