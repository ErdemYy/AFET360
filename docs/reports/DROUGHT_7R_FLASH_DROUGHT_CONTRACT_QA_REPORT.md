# AFET360 — DROUGHT-7R Flash Drought Bilimsel Sözleşme QA Raporu

- **Orijinal Yöntem vs AFET360 Uyarlaması:** Ford & Labosier (2017) orijinal ABD `0–40 cm` kök bölgesi tanımı ile AFET360 `0–7 cm` yüzey ve `0–100 cm` kök bölgesi uyarlamaları açıkça ayrılmıştır (`AFET360_*_ADAPTATION_NOT_IDENTICAL_TO_ORIGINAL_0_40CM`).
- **Sertleştirilen Korumalar:** Mükerrer gün reddi, geçersiz takvim tarihi reddi, sırasız günlük kayıt reddi, eksik tam yılların korunması, mükerrer `(year, pentad)` reddi, sabit referans (`CONSTANT_SERIES` -> NaN), `[0, 100]` dışı yüzdelik reddi, ardışık olmayan pentad zıplamalarının reddi, `region_id` bazlı benzersiz `event_id`.
- **Persisted-Parameter Recomputation Round-Trip QA:** `max_abs_diff = 0.0` (**PASS**).
