# AFET360 — AVALANCHE-5 Veri Kalitesi ve Artifact Provenance Raporu

**Tarih:** 27 Aralık 2026 · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. Özet Veri Kalitesi ve Donanım Metrikleri

- **Özet Artifact:** `av5_dynamic_triggers_summary.json` · **SHA-256:** `7d960e1a15060a5da669ff00b309e2618e455d8246edfc5eedc2505915df0378`
- **Saatlik ERA5-Land Zaman Tamlığı:** `18 / 18` pilot-epizot (`4.320 / 4.320` adım) `PASS`, `0` mükerrer, `0` eksik saat, `0` negatif deaccumulation anomalisi, `0` Rain-on-Snow fiziksel tutarsızlığı.
- **Kaynak & Donanım Bütçesi:**
  - Yeni dış transfer: `48,2615 MiB <= 250 MiB` (`0 B` retry; smoke `0,223 MiB <= 20 MiB`)
  - Peak OS RSS: `168,32 MiB <= 2 GiB`
  - Yerel disk: `48,27 MiB <= 2 GiB`
  - CPU: `<= 2` thread, `12,41 s`

## 2. Açık Bilimsel Sınırlamalar

1. `0,1°` (~9 km) ERA5-Land grid rüzgârı ve 2 m sıcaklığı dağ yamacı/sırtı mikro-iklimini ve kar yüzeyi sıcaklığını temsil etmez.
2. Doğrudan yüksek irtifa (`>= 2.000 m`) meteoroloji/kar istasyonu (`0/59` GHCN `>= 2.000 m`; MGM `BLOCKED_PERMISSION_REQUIRED`), kar paketi stratigrafisi ve zayıf tabaka gözlemi mevcut değildir.
3. Yalnızca 4 statik Winstral `Sx` azimutu mevcuttur (`9/18` pilot-epizotta rüzgâr yönü desteklenmemiştir).
4. `HN24/48/72` doğrudan ölçümü yoktur; tüm eşikler kalibre edilmemiştir; `strict_as_of_eligible = false`; `negative_label_count = 0`.
5. Yerel Docker kapalı olduğundan yerel izole PostGIS import `NOT_RUN` (GitHub Full CI içinde PostGIS upgrade/downgrade/upgrade, recovery ve read-only izinleri doğrulanır).
