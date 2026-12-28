# AFET360 — TSUNAMI-1 Veri Kalitesi Raporu (`TSUNAMI_1_DATA_QUALITY_REPORT.md`)

| Veri Boyutu | TSUNAMI-1 Durumu | Gerçek Kanıt | Açık Bilimsel Boşluk |
| --- | --- | --- | --- |
| Ulusal Kıyı Coğrafyası | `VERIFIED_SCALE_DEPENDENT` | 81 il geoBoundaries + Natural Earth 10m; 28/28 kıyı ili tam uzlaşma; 8 sınıflı sınır ayrımı | 1:10M ölçek dar koy/liman mikro kıyı girintilerini çözmez |
| GEBCO Batimetri | `ACQUIRED_VERIFIED_REGIONAL` | `GEBCO_2020` 15s (`2881×5521`), `12/12` QA PASS, `30,41 MiB` | `361×462 m` boğaz/liman için kaba; `TID` katmanı bütçe dışı |
| EMODnet Batimetri | `ACQUIRED_VERIFIED_4_BASINS` | `DTM 2024` 3,75s 4 öncelikli havza, `12/12` QA PASS, `180,03 MiB` | `87–116 m` İstanbul Boğazı ve limanlar için yetersiz; `CHART_DATUM_LAT` |
| Kıyı Topografyası (DEM) | `PARTIAL_ACQUIRED_DSM` | `34/51` kıyı paftası (`9` yerel yeniden kullanım + `25` yeni, `549,62 MiB`) | `17` eksik Karadeniz paftası (bütçe kilidi); 30 m **DSM** (bare-earth DTM değil) |
| Dikey Datum Uzlaştırması | `NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL` | 6 datum incelendi, `0` doğrulanmış dönüşüm artifact'ı | HGM TUDKA-99 ve MDT/LAT dönüşüm grid'leri henüz edinilmedi |
| Tarihsel Envanter & Mareograf | `DEFERRED_TO_TS2` | TSUNAMI-0R sözleşmesi hazır (`ts0r.contracts.v2`) | TSUNAMI-2 onayını bekler |
