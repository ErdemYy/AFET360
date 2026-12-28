# AFET360 — LS-4 Epizot Tarih Kanıtı ve Zamansal Hassasiyet Raporu

**Tarih:** 2026-12-16  
**Aşama:** LS-4 — Spatiotemporal Research & Dynamic Triggering Factors  
**Birincil Kaynak:** Çömert, Tanyaş, Lombardo & Görüm (2025), *Engineering Geology* 355:108258 (`DOI: 10.1016/j.enggeo.2025.108258`, Zenodo `15017591`, CC BY 4.0)

---

## 1. 8 Doğu Karadeniz Yağış Epizodunun Doğrulanmış Tarih Tablosu

> **Bilimsel Kural:** Dosya/klasör adında yalnız yıl bulunması kesin gün kanıtı değildir. Bireysel heyelanların yağış epizodu içindeki kesin kayma saati bilinmediğinden tüm `EXACT_DATE` epizotlarında olay-öncesi konservatif UTC kesim (`reference_cutoff_utc = 00:00Z`) uygulanır. Yalnız yıl hassasiyeti bulunan 3 epizotta (`hopa_2012`, `kaptanpasa_2015`, `of_2020`) 24s/72s öncül yağış üretimi **kesinlikle engellenmiştir**.

| Epizot ID | İl | Footprint (%) | Tarih Hassasiyeti | Kaynak Olay Aralığı (UTC) | Konservatif Kesim (`cutoff_utc`) | Öncül Özellik Uygunluğu | Kanıt Sınıfı |
|---|---|---:|---|---|---|---|---|
| `hopa_2012` | Artvin (`TR-08`) | `26` (`%0,25`) | **`YEAR`** | `NULL` (2012) | `NULL` | **BLOCKED** | `FILENAME_YEAR_ONLY_UNCORROBORATED_DAY` |
| `hopa_2015` | Artvin (`TR-08`) | `1.367` (`%13,39`) | **`EXACT_DATE`** | `2015-08-24`..`2015-08-25` | `2015-08-24T00:00Z` | **ELIGIBLE** | `PEER_REVIEWED_AND_DISASTER_REPORT_CORROBORATED` |
| `kaptanpasa_2015` | Rize (`TR-53`) | `67` (`%0,66`) | **`YEAR`** | `NULL` (2015) | `NULL` | **BLOCKED** | `FILENAME_YEAR_ONLY_UNCORROBORATED_DAY` |
| `persembe_2016` | Ordu (`TR-52`) | `633` (`%6,20`) | **`EXACT_DATE`** | `2016-07-04`..`2016-07-06` | `2016-07-04T00:00Z` | **ELIGIBLE** | `PEER_REVIEWED_AND_DISASTER_REPORT_CORROBORATED` |
| `besikduzu_2016` | Trabzon (`TR-61`) | `719` (`%7,04`) | **`EXACT_DATE`** | `2016-09-21`..`2016-09-22` | `2016-09-21T00:00Z` | **ELIGIBLE** | `PEER_REVIEWED_AND_DISASTER_REPORT_CORROBORATED` |
| `kaptanpasa_2017` | Rize (`TR-53`) | `1.142` (`%11,19`) | **`EXACT_DATE`** | `2017-09-27`..`2017-10-04` | `2017-09-27T00:00Z` | **ELIGIBLE** | `PEER_REVIEWED_AND_DISASTER_REPORT_CORROBORATED` |
| `dogankent_2020` | Giresun (`TR-28`) | `5.957` (`%58,37`) | **`EXACT_DATE`** | `2020-08-22`..`2020-08-23` | `2020-08-22T00:00Z` | **ELIGIBLE** | `PEER_REVIEWED_AND_DISASTER_REPORT_CORROBORATED` |
| `of_2020` | Trabzon (`TR-61`) | `295` (`%2,89`) | **`YEAR`** | `NULL` (2020) | `NULL` | **BLOCKED** | `FILENAME_YEAR_ONLY_UNCORROBORATED_DAY` |
| **Toplam** | **5 il** | **`10.206` (`%100`)** | **5 `EXACT_DATE` / 3 `YEAR`** | — | — | **5 Uygun (`9.818`) / 3 Engelli (`388`)** | — |
