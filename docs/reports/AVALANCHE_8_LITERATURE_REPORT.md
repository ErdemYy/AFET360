# AFET360 — AVALANCHE-8 Bilimsel Literatür ve Yöntem Raporu

**Tarih:** 27 Aralık 2026 · **Revizyon:** `av8.model_verification.v1` · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. Kapsam ve Türkiye Aktarılabilirlik Kuralı

Avrupa Alpleri, Norveç veya Kuzey Amerika çığ literatüründeki yöntem ve eşikler yalnızca bilimsel referans olarak kaydedilmiş olup **Türkiye için doğrulanmış kabul edilmez** (`NOT_CALIBRATED`, `FOREIGN_REFERENCE_NOT_CALIBRATED_FOR_TURKIYE`).

## 2. Doğrulanmış Literatür Sicili (10 Temel Kaynak)

| Kimlik | Konu | Yazar / Yıl | DOI / URL | Erişim Kapsamı | Türkiye Aktarılabilirlik Sınırı |
| --- | --- | --- | --- | --- | --- |
| `buhler_2018_nhess` | PRA Doğrulaması | Bühler et al. (2018) | `10.5194/nhess-18-3235-2018` | Açık Erişim / DOI | İsviçre 5 m DEM ve gözlenmiş başlangıç poligonlarıyla doğrulandı; Türkiye'de 30 m DSM ve `0` başlangıç poligonu var |
| `veitinger_2016_tc` | Topografik Duyarlılık | Veitinger et al. (2016) | `10.5194/tc-10-1999-2016` | Açık Erişim / DOI | Alp kış arazisi bulanık eşikleri Anadolu karasal/Karadeniz kar iklimlerine kalibre değildir |
| `schweizer_2020_crst` | Envanter & Gözlem Yanlılığı | Schweizer et al. (2020) | `10.5194/tc-14-737-2020` | Açık Erişim / DOI | Yerleşim/karayolu odaklı raporlama yanlılığı; kayıt yokluğu olay yokluğu değildir |
| `fierz_2009_iuss` | Kar Paketi Gözlemleri | Fierz et al. (2009) | UNESCO-IHP IHP-VII No. 83 | Açık Erişim | Uluslararası stratigrafi standardı; Türkiye için açık ulusal profil arşivi yoktur |
| `mayer_2022_tc` | Meteorolojik Tetikleyici | Mayer et al. (2022) | `10.5194/tc-16-4593-2022` | Açık Erişim / DOI | Yüksek irtifa AWS ve SNOWPACK fiziği gerektirir; Türkiye'de mevcut değil |
| `bakkehoi_1983_jog` | Yayılım Senaryoları | Bakkehøi et al. (1983) | `10.3189/S0260305500005188` | Açık Erişim / DOI | Norveç regresyonu (`n=206`); Türkiye'ye kalibre edilmemiştir |
| `gneiting_2007_jasa` | Olasılıksal Doğrulama | Gneiting & Raftery (2007) | `10.1198/016214506000001437` | Hakemli Standart | Doğrulanmış pozitif ve negatif etiket gerektirir (`0` negatif etiket engeli) |
| `roberts_2017_ecography` | Mekânsal-Zamansal CV | Roberts et al. (2017) | `10.1111/ecog.02881` | Açık Erişim / DOI | Komşu DEM hücrelerinin rastgele ayrılmasını yasaklar; blok/sezon CV zorunludur |
| `bekker_2020_ml` | Nadir Olay / PU Learning | Bekker & Davis (2020) | `10.1007/s10994-020-05877-5` | Açık Erişim / DOI | Etiketsiz dağ günlerinin negatif örnek sayılamayacağını resmileştirir |
| `wilks_2019_book` | Belirsizlik & Doğrulama | Wilks (2019) | `10.1016/C2017-0-03921-6` | Hakemli Standart | Brier Skill Score, ETS, güvenilirlik diyagramı ve blok bootstrap |
