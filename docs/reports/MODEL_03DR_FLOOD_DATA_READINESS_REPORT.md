# AFET360 — MODEL-03D-R: Ulusal Sel/Taşkın Veri Yeterliliği ve Hazırlık Raporu

- **Tarih:** 1 Ocak 2027
- **Dal / PR / Checkpoint:** `antigravity/model02-multihazard-kaggle-training` · PR #74 · `8230b39811c699385f448daa6d40457fba7290e5`
- **Yeni Harici Veri İndirmesi:** **`0 B`** *(tüm mevcut MODEL-03D ve FL-1..FL-3R arşivleri çevrimdışı SHA-256 doğrulamasıyla yeniden kullanıldı)*
- **Ulusal `FL-P1..P4` Durumu:** **`OPERATIONAL_BLOCKED`** (`supervised_training_permitted=false`) · `NOT_CALIBRATED` · `forecast_active=false` · `official_warning=false` · `validated_inundation_prediction=false` · `lightgbm_blocked=true`

---

## 1. Yeniden Kullanılan Doğrulanmış Arşivlerin Bağımsız SHA-256 Kanıtı (`10/10 OK`)

| Arşiv Dosyası | Boyut (B) | Bağımsız SHA-256 |
| --- | ---: | --- |
| `glofas_v4_pilot_smoke.npz` (`4` pilot, `1997–2025`, `10.592` geçerli gün/pilot) | `132.586` | `194950af531271655c20a39b0359922d27629c2469296abdd2b7459c81620324` |
| `EMSR868_AOI01_DEL_PRODUCT_v1.zip` (`175` geçerli poligon) | `9.617.391` | `68fb9b9f5da7b64ea1e6f2df9ec10c15da1412278f4fa6cd452315988a69b406` |
| `EMSR868_AOI02_DEL_PRODUCT_v2.zip` (`608` geçerli poligon) | `12.996.526` | `17d16ed74443501dcfaf25730bcebaf2ee505bb333110858428ddfce92bff321` |
| `model03d_manifest.json` | `48.158` | `d570d78760f7b41641fe3f1c54e7b45388f40e91eade22a2c638e0e6ddcc70f5` |
| `fl1_summary.json` | `2.040` | `3485673dc1f37ca441d179f9bf6bdec5c032a52ccf2abbe0f74087cfdf12d3ae` |
| `hydrobasins_l6_index.json` (`239` havza) | `118.759` | `e0f11926de8d6e74029d68b497d7ca33ba08e32a85d1c8eb304e44bc5575b9e0` |
| `hydrobasins_l8_index.json` (`2.416` alt havza) | `1.198.192` | `2181961900260c93b8cbeaf6d0596d212882a9d4151d38ba06efaf6bd52c8f70` |
| `hydrorivers_index.json` (`49.900` akarsu kolu) | `4.057.776` | `4de27da2efc0f55c47821447a992d22b1a7f400e323b2df437226d7df38278fc` |
| `crosswalk_province_hybas_l6.json` (`438` bağ, `433` non-sliver) | `176.947` | `8510f439ade18235f9e49914a437bd476696fde19651782bec01b64fa514931e` |
| `provinces_index.json` (`81` il, `780.043,46 km²`) | `52.254` | `5a4a36eff1d1448275a47c5cce6a26998e91cfad73c5216d4788fb4859acee09` |

---

## 2. Temel Bilimsel Yeterlilik Özeti

1. **Coğrafi ve Hidrografik Altyapı Hazır:** `81` il, `239` L6 havza, `2.416` L8 alt havza (sıfır çift sayım), `49.900` HydroRIVERS kolu (`226.429,07 km`) ve `114/118` Copernicus DEM GLO-30 paftası (`30 m` DSM) mevcuttur.
2. **81 İl Coğrafi Kapsamı ≠ 81 İl Model Yeterliliği:** `national_81_province_model_readiness = False`. Ulusal denetimli taşkın modeli için eksik olan temel bileşenler: (a) çok-olaylı ve coğrafi olarak çeşitli bağımsız uydu/saha taşkın ayak izleri (şu an yalnızca `1` sınır aşan CEMS olayı: `EMSR868`), (b) DSİ Akım Gözlem İstasyonları (AGİ) yer ölçümleri (`0/81`), (c) tamamlanmış `105/105` günlük ERA5 arşivi (aktif `run-loop` devam ediyor), (d) EWDS `cems-glofas-historical` politika onayı ve (e) `FL-P4` için çıplak zemin kentsel DTM.
3. **Ayrıştırılmış Pilot Hidrolojik Araştırma:** `fl-glofas-03dr-20270101T152854Z-2d2109c7` çalışması 4 pilotta 5 model ve `1g`/`3g`/`7g` vadelerde `11/12` referans üstünlüğü göstermiştir, ancak bu çıktı yalnızca **`FL_GLOFAS_PILOT_HYDROLOGICAL_RESEARCH_ARTIFACT`** sınıfındadır (`FL-P3` veya DSİ ölçümü değildir).
