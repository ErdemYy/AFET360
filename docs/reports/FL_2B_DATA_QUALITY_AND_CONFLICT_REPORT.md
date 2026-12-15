# AFET360 — FL-2B Gerçek Veri Kalitesi, Mükerrerlik ve Çelişki Raporu

**Tarih:** 14 Aralık 2026  

---

## 1. Gerçek Kayıtlar Üzerinde Q01–Q10 Sonuçları (`n = 63`)

| Kural | PASS | FAIL / Uyarı | Açıklama |
| --- | ---: | ---: | --- |
| `Q01_SOURCE_ID_PRESENT` .. `Q08_IMPACT_NULL_SEMANTICS` | 63 | 0 | Tüm kayıtlar geçerli kaynak, tarih, SRID 4326, lisans ve NULL etki semantiğine sahip |
| `Q09_DEDUP_CHECK_PERFORMED` | 63 | 0 | 63 kayıt kendi arasında tam karşılaştırıldı (`1` çift `MANUAL_REVIEW`) |
| `Q10_CROSS_SOURCE_CONFLICT_CHECK` | 61 | **2** | `61` tek-kaynaklı (`NOT_APPLICABLE`), `2` kayıtta gerçek kaynaklar arası çelişki (`CONFLICTS_FOUND`) |

---

## 2. Mükerrerlik, Çelişki ve Eksik Veri Oranları

- **Mükerrerlik Kararları:** `MANUAL_REVIEW`: **1** çift (DFO ve CEMS arasında; çok günlük/farklı geometri ve tür nedeniyle otomatik birleştirilmedi, inceleme kuyruğuna alındı), `CONFIRMED_DUPLICATE`: **0**.
- **Kaynaklar Arası Çelişki Alanları:** `start_time` (1), `event_type` (1), `geometry` (1). İki kaynak değeri de silinmeden korundu; doğrulama statüsü `CONFLICTING` olarak işaretlendi (`SOURCE_VERIFIED`: **61**, `CONFLICTING`: **2**).
- **Can Kaybı `NULL` Semantiği:** **50 / 63** (%79,4) kayıtta pozitif can kaybı raporlandı; **13 / 63** (%20,6) kayıtta raporlanmayan/doğrulanmamış değer **`NULL`** olarak korundu (asla `0` yapılmadı).
- **Eksik Başlangıç Tarihi / Geometri:** `0 / 63` (%0).


---

> [!IMPORTANT]
> **FL-2C Düzeltme Notu (2026-12-15, Revizyon `FL-2C-v1`):**
> - Q09 artık `batch_comparison_status = ASSESSED` (63 aday, 1.953 çift, 1 `MANUAL_REVIEW`) ile `database_comparison_status = NOT_RUN` durumunu kesin olarak ayırır.
> - Q10: `61 NOT_APPLICABLE`, `2 CONFLICTS_FOUND` (`DFO-4764 / EMSR364` geometri uyuşmazlığı; `eventTime=NULL` ve `event_type=UNKNOWN` düzeltmesiyle yapay tarih/tür çelişkileri kalktı).
> - Ayrıntılar: `docs/reports/FL_2C_CANONICAL_EVENT_AND_QA_REPORT.md`.
