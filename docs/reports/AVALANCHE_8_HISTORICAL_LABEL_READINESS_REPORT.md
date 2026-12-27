# AFET360 — AVALANCHE-8 Tarihsel Etiket Yeterliliği Denetim Raporu

**Tarih:** 27 Aralık 2026 · **Kaynak:** AV-2R Kanonik Envanter (`11` bağımsız olay / `13` ham kaynak kaydı)

## 1. Bağımsız Olay vs Kaynak Kayıt Ayrımı

- **Bağımsız Kanonik Olay Sayısı:** `11` (`duplicate_reports_counted_as_independent_samples = false`)
- **Ham Kaynak Kayıt Sayısı:** `13` (`0` çoklu bağımsız belge doğrulamalı olay; tamamı tek açık erişimli CC-BY-3.0 belgeden)
- **7 Ayrı Etiket Türü Dağılımı:**
  - `VERIFIED_AVALANCHE_EVENT` (tek kaynak belgeli): `11`
  - `APPROXIMATE_EVENT_LOCATION`: `11` (`7` `SETTLEMENT_CENTROID`, `4` `ADMIN_PROVINCE_ONLY`)
  - `OBSERVED_RELEASE_POLYGON`: **`0`**
  - `OBSERVED_RUNOUT_FOOTPRINT`: **`0`**
  - `DOCUMENTED_IMPACT` (`impact_verified=true`): **`5`**
  - `UNVERIFIED_CANDIDATE`: `0`
  - `UNKNOWN_EVENT_STATUS`: `0`

## 2. Görev Bazlı Uygunluk Sonuçları (`11` Kanonik Olay)

| Bilimsel Doğrulama Görevi | Uygun Olay Sayısı | Kök Neden |
| --- | ---: | --- |
| **Mekânsal Doğrulama (PRA)** | **`0 / 11`** | Hiçbir olayda kesin başlangıç poligonu veya noktası yok |
| **Zamansal Doğrulama** | **`6 / 11`** | `1` `EXACT_MINUTE`, `1` `EXACT_HOUR`, `4` `EXACT_DAY` |
| **Meteorolojik Eşleştirme** | **`2 / 11`** | Hem gün/saat hassasiyeti hem koordinat hem >=1950 koşulu (Üzengili 1993 ardışık 2 olay; konum hâlâ yerleşim merkezi) |
| **Yayılım (Runout) Doğrulaması** | **`0 / 11`** | Gözlenmiş yayılım ayak izi (`OBSERVED_RUNOUT_FOOTPRINT`) yok |
| **Belgelenmiş Etki Doğrulaması** | **`5 / 11`** | 1993 Üzengili, 1981 & 1850s Yaylaönü, 2009 Zigana, 2006 Aladağlar (`impact_verified=true`) |
