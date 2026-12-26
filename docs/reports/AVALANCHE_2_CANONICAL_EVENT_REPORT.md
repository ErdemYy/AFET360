# AFET360 — AVALANCHE-2 Kanonik Çığ Olayları Raporu (`AVALANCHE_2_CANONICAL_EVENT_REPORT`)

**Tarih:** 26 Aralık 2026 · **Faz:** `AVALANCHE-2` · **Seviye:** `Level 3 — CANONICAL_AVALANCHE_EVENT`  
**Özet SHA-256:** `ddcecedd9a52dc49cefb4a69d88a34328a867c3107d86b2feff26c4370b7963f`

---

## 1. Kanonik Bağımsız Olaylar (`11` Olay, `12` Kanıt Bağlantısı)

| # | Olay Kimliği | İl | Konum | Olay Serisi | Zaman / Hassasiyet | Geometri Sınıfı | Çığ Türü | Kanıt Statüsü |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `av2ev_0c36a966ac5fbaa1` | Bayburt | Üzengili (2. yıkıcı çığ) | `SEQUENTIAL_AVALANCHE_PAIR` | `1993-01-18T05:30Z` (`EXACT_MINUTE`) | `SETTLEMENT_CENTROID` | `DRY_SLAB` | `CORROBORATED_MULTI_SOURCE` |
| 2 | `av2ev_7ee88e3af125b31c` | Bayburt | Üzengili (1. kanal dolduran çığ) | `SEQUENTIAL_AVALANCHE_PAIR` | `1993-01-18T05:25Z` (`EXACT_HOUR`) | `SETTLEMENT_CENTROID` | `UNKNOWN` | `VERIFIED_PEER_REVIEWED` |
| 3 | `av2ev_3a103c28cbead4b0` | Bayburt | Üzengili köyü | `SINGLE_AVALANCHE` | `1890` (`YEAR_ONLY`) | `SETTLEMENT_CENTROID` | `UNKNOWN` | `UNVERIFIED_REPORT` |
| 4 | `av2ev_97a1ca4f616c319c` | Trabzon | Yaylaönü köyü | `SINGLE_AVALANCHE` | `1981` (`YEAR_ONLY`) | `SETTLEMENT_CENTROID` | `UNKNOWN` | `VERIFIED_PEER_REVIEWED` |
| 5 | `av2ev_4e0747409f5cfc67` | Trabzon | Yaylaönü köyü | `SINGLE_AVALANCHE` | `1850s` (`UNKNOWN`) | `SETTLEMENT_CENTROID` | `UNKNOWN` | `VERIFIED_PEER_REVIEWED` |
| 6 | `av2ev_c33302f9d3a2f2e7` | Trabzon | Yaylaönü köyü | `SINGLE_AVALANCHE` | `1974` (`YEAR_ONLY`) | `SETTLEMENT_CENTROID` | `UNKNOWN` | `VERIFIED_PEER_REVIEWED` |
| 7 | `av2ev_a9a473a1e91d46e8` | Trabzon | Yaylaönü köyü | `SINGLE_AVALANCHE` | `1993` (`YEAR_ONLY`) | `SETTLEMENT_CENTROID` | `UNKNOWN` | `VERIFIED_PEER_REVIEWED` |
| 8 | `av2ev_1eb6b7f0...` | Trabzon | Zigana Geçidi | `SINGLE_AVALANCHE` | `2009-01-25` (`EXACT_DAY`) | `ADMIN_PROVINCE_ONLY` | `UNKNOWN` | `VERIFIED_PEER_REVIEWED` |
| 9 | `av2ev_3e3f...` | Niğde | Demirkazık / Aladağlar | `SINGLE_AVALANCHE` | `2006-02-11` (`EXACT_DAY`) | `ADMIN_PROVINCE_ONLY` | `UNKNOWN` | `VERIFIED_PEER_REVIEWED` |
| 10 | `av2ev_f02...` | Kastamonu | Kastamonu (25 Ara 1992) | `MULTI_AVALANCHE_CYCLE` | `1992-12-25` (`EXACT_DAY`) | `ADMIN_PROVINCE_ONLY` | `UNKNOWN` | `VERIFIED_PEER_REVIEWED` |
| 11 | `av2ev_d84...` | Kastamonu | Kastamonu (30 Ara 1992) | `MULTI_AVALANCHE_CYCLE` | `1992-12-30` (`EXACT_DAY`) | `ADMIN_PROVINCE_ONLY` | `UNKNOWN` | `VERIFIED_PEER_REVIEWED` |

- **Beyan Edilmiş vs Model Türetimli Ölçümler:** Üzengili (`70 cm` taze kar, `7–10 m` birikinti) ve Yaylaönü (`90–100 cm` kar, `~2.000 m` mesafe, `6–7 m` birikinti) saha gözlemleri `observed_measurements` içinde; RAMMS için kullanılan `160 cm` başlangıç derinliği ve `>60.000 m³` hacim varsayımları ise kesin olarak `model_derived_estimates` içinde ayrı tutulmuştur. Belgelenmeyen tüm ölçümler `NULL`'dır.
