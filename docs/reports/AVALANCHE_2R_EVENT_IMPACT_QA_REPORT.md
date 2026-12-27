# AFET360 — AVALANCHE-2R Kanonik Olay, Etki ve Arazi Bütünlüğü QA Raporu

**Tarih:** 27 Aralık 2026 · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

---

## 1. 11 Kanonik Olay ve Olay Serisi Ayrımı

| Kategori | Sayı | Olaylar / Koruma |
| --- | ---: | --- |
| `SINGLE_AVALANCHE` | 7 | Üzengili ~1890, Yaylaönü 1850s / 1974 / 1981 / 1993, Demirkazık 2006-02-11, Zigana 2009-01-25 |
| `SEQUENTIAL_AVALANCHE_PAIR` | 2 | Üzengili 1993-01-18 1. kanal dolduran çığ (`relative_event_order=1`) ve 2. yıkıcı çığ (`relative_event_order=2`) |
| `MULTI_AVALANCHE_CYCLE` | 2 | Kastamonu 1992-12-25 (`relative_event_order=1`) ve 1992-12-30 (`relative_event_order=2`) |
| `AMBIGUOUS_MANUAL_REVIEW_REQUIRED` (aday, kanonik değil) | 1 | Kastamonu Kayaarkası Aralık 1992 (25 vs 30 Aralık belirsiz; otomatik birleştirilmedi, 12. kanonik olay olarak eklenip çifte sayılmadı) |

## 2. Etki ve Ölçüm Ayrımı

- **Tekil olay etkileri (`SINGLE_EVENT_DOCUMENTED`)**: 6 olay (Üzengili 1993-2, Üzengili ~1890 sözlü, Yaylaönü 1981, Yaylaönü 1850s, Demirkazık 2006, Zigana 2009).
- **Bildirilmemiş etkiler (`UNREPORTED_NULL`)**: 5 olay (Üzengili 1993-1, Yaylaönü 1974, Yaylaönü 1993, Kastamonu 1992-12-25, Kastamonu 1992-12-30). Bildirilmemiş değerler kesinlikle `NULL` olarak tutulur, asla `0` yapılmaz.
- **Olay serisi toplu etkisi (`MULTI_EVENT_AGGREGATE`)**: Kastamonu 25+30 Aralık 1992 birleşik etkisi (`13` can kaybı, `2` yaralı, `17` hasarlı ev) tekil olaylara bölünmeden ayrı `event_id = NULL` kaydında izole edilmiştir.
- **Ulusal arşiv toplamı (`NATIONAL_ARCHIVE_AGGREGATE`)**: GDDA 1951–2006 özeti (`676` olay, `1.325` can kaybı, `365` yaralı) tekil kanonik olaylarla asla toplanmaz.
- **Gözlemlenmiş vs Modelden Türetilmiş Ölçümler**: Alan gözlemleri (`observed_measurements_json`) ile RAMMS/geri-hesaplama çıktıları (`model_derived_estimates_json`, örn. `160 cm` kopma derinliği, `>60.000 m³` hacim) birbirinden ayrılmıştır.

## 3. Yerleşim Merkezi vs Başlangıç Alanı Koruması

- AV-1R DEM eşleşmesi yapılan **7** yerleşim bağlamlı olayın (`SETTLEMENT_CENTROID`) tamamında `coverage_status = MATCHED_SITE_CONTEXT_ONLY_NOT_RELEASE`, `release_terrain_eligible = FALSE` ve `release_slope_deg = NULL` korunmuştur (`rel_nonnull = 0`).
- Koordinatı bulunmayan **4** olay (`ADMIN_PROVINCE_ONLY`) için sentetik koordinat üretilmemiştir.
- Tüm 3 eğitim hedefi için `eligible_positive_candidate_count = 0` ve `negative_label_count = 0` korunmuştur.
