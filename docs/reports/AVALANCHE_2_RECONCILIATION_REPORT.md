# AFET360 — AVALANCHE-2 Mükerrer Kayıt ve Uzlaştırma Raporu (`AVALANCHE_2_RECONCILIATION_REPORT`)

**Tarih:** 26 Aralık 2026 · **Faz:** `AVALANCHE-2` · **Seviye:** `Level 2 — RECONCILIATION_CANDIDATE`

---

## 1. Uzlaştırma Kararları (`4` Aday, `0` Belirsiz Otomatik Birleştirme)

| # | Çift / Konu | Karar (`decision`) | `auto_merged` | Gerekçe (`reconciliation_evidence`) |
| --- | --- | --- | --- | --- |
| 1 | Üzengili 1993 (`Gürer & Naaim 1993` ↔ `GDDA / Aydın 2014`) | `MERGED_SAME_EVENT` | `false` | Aynı 18 Ocak 1993 07:30 LT yıkıcı olayı (59 ölüm, 21 yaralı, 85 ev) iki farklı birincil atıftan geldiği için tek kanonik olayda birleştirildi (`2` kanıt bağlantısı). |
| 2 | Üzengili 1993 1. çığ ↔ 2. çığ (dakikalar sonra) | `KEPT_SEPARATE_SEQUENTIAL_PAIR` | `false` | Aydın vd. (2014) Sec 4.1 & 7.1, ilk çığın kanalı doldurduğunu, dakikalar sonra ikinci çığın dolu kanal üzerinden köye ulaştığını belgeler; `SEQUENTIAL_AVALANCHE_PAIR` olarak ayrı korundu. |
| 3 | Kastamonu `25 Ara 1992` ↔ `30 Ara 1992` | `KEPT_SEPARATE_DISTINCT_DATES` | `false` | Aynı ay/ilde fakat farklı günlerde gerçekleşen iki ayrı olay; otomatik birleştirilmedi, ortak etki ayrı `MULTI_EVENT_AGGREGATE` kaydında tutuldu. |
| 4 | Kastamonu `Kayaarkası (Köse 2010)` ↔ `25 Ara 1992` | `AMBIGUOUS_MANUAL_REVIEW_REQUIRED` | `false` | Yayın Kayaarkası'nın Aralık 1992'deki iki olaydan hangisi olduğunu belirtmediğinden **asla otomatik birleştirilmedi** ve manuel inceleme kuyruğunda tutuldu. |
