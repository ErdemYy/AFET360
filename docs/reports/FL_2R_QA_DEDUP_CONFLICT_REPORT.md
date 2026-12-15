# AFET360 — FL-2R Q09 Mükerrerlik, Q10 Çelişki ve Kanıt Aktarımı Raporu

**Tarih:** 14 Aralık 2026  
**Ajan:** Google Antigravity  

---

## 1. Q09 — İki Seviyeli Gerçek Mükerrerlik Denetimi

1. **Aday Ön Filtrelemesi (`_fetch_db_candidates`):** Veritabanındaki aktif olaylar `start_time BETWEEN (t - 4 gün) AND (t + 4 gün)` (veya `start_time IS NULL`) ve `is_synthetic` eşleşmesiyle en fazla 250 aday olarak çekilir; tam tablo O(n²) taraması önlenir.
2. **İki Seviyeli Karşılaştırma:** Her yeni kayıt hem mevcut PostGIS kayıtlarıyla hem de aynı batch içindeki önceki kayıtlarla karşılaştırılır.
3. **Kararlar:** `CONFIRMED_DUPLICATE` (yalnız çapraz referans veya ≤1 gün + geometri kesişimi + aynı olay türü; aynı il + yakın tarih tek başına yeterli değildir), `POSSIBLE_DUPLICATE`, `MANUAL_REVIEW`, `DISTINCT_EVENT`.
4. **Dürüst Raporlama:** Karşılaştırma çalıştırılmadıysa Q09 `passed=False` ve `NOT_ASSESSED` döner.

---

## 2. Q10 — Gerçek Kaynaklar Arası Çelişki Denetimi

`FloodEventConflictDetector.assess_pair` aynı olaya bağlanan farklı kaynaklar arasında şu alanları karşılaştırır:
- Başlangıç tarihi (`>1 gün` fark)
- Olay türü (`UNKNOWN` dışındaki farklı sınıflandırmalar)
- Geometri (her ikisi de mevcut ve mekânsal olarak ayrık)
- Etki metrikleri (aynı `metric_type` + `unit`, her ikisi de `non-NULL` ve farklı değer; `NULL` asla çelişki sayılmaz; çelişkili her iki kaynak değeri de korunur)

Açık Q10 statüleri: `NOT_ASSESSED`, `NOT_APPLICABLE` (tek kaynak), `NO_CONFLICTS_FOUND`, `CONFLICTS_FOUND`.

---

## 3. İdempotent Kanıt Aktarımı (`flood.flood_event_evidence`)

`RawHistoricalFloodRecord.evidence_items` içindeki her kayıt `(event_id, source_id, evidence_type, evidence_ref)` anahtarıyla mükerrerlik olmadan `flood.flood_event_evidence` tablosuna aktarılır. Telifli tam metin kopyalanmaz; özet 500 karakterle sınırlı metadata/URL/DOI referansı olarak saklanır.


---

> [!IMPORTANT]
> **FL-2C QA/Dedup Düzeltme Notu (2026-12-15):** Q09 artık `batch_comparison_status` (`ASSESSED`) ve `database_comparison_status` (`NOT_RUN` dry-run / `ASSESSED` commit) metriklerini ayrı raporlar. `DFO-4764 / EMSR364` çifti `activation_time_proxy_manual_review_only` sinyaliyle `MANUAL_REVIEW` olarak korunur ve otomatik birleştirilmez.
