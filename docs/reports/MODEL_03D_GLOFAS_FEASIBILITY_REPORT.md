# AFET360 — MODEL-03D: GloFAS Fizibilite ve Pilot Smoke Denetim Raporu

- **Tarih:** 1 Ocak 2027
- **Birincil Doğrudan Kaynak:** Copernicus EWDS `cems-glofas-historical` (`DOI: 10.24381/cds.a4fdd6b9`)
- **Pilot Smoke Kaynağı:** Copernicus CEMS GloFAS v4 (`0,05°` LISFLOOD reanaliz) · Open-Meteo Flood API (`CC-BY-4.0`)
- **Veri Sınıfı:** **`HYDROLOGICAL_MODEL_REANALYSIS_NOT_GAUGE_OBSERVATION`** (`dsi_gauge_equivalent=false`, `independent_flood_ground_truth=false`)

---

## 1. Doğrudan Copernicus EWDS Erişim ve Lisans Doğrulaması

- **Katalog Erişimi:** `HTTP 200` (`https://ewds.climate.copernicus.eu/api/catalogue/v1/collections/cems-glofas-historical`).
- **Güncel Ürün Sürümleri:** `version_5_0` (**Operational**) ve `version_4_0` (Legacy); hidrolojik model `lisflood`; ürün tipleri `consolidated` ve `intermediate`.
- **Değişkenler:** `average_river_discharge_in_the_last_24_hours` (`m³/s`), `runoff_water_equivalent`, `snow_depth_water_equivalent`, `soil_wetness_index`.
- **Zamansal Kapsam (EWDS):** `1979-01-01` – `2026-12-30` (günlük).
- **Yetkilendirme ve Politika Durumu:** Mevcut `~/.cdsapirc` anahtarı salt okunur bellek içi kontrolle EWDS uç noktasında tanındı (`~/.cdsapirc` değiştirilmedi), ancak EWDS **`HTTP 403`** döndürdü:
  > `Missing policies are: Terms of use of the CEMS Early Warning Data Store (rev. 11) - https://ewds.climate.copernicus.eu/licences/terms-of-use-cems`
- **Aksiyon:** Politika kabulü yapılmadan doğrudan EWDS indirmesi başlatılmadı (`direct_ewds_download_permitted=false`). Kullanıcı EWDS arayüzünden ilgili lisansı onayladığında ulusal `version_5_0` NetCDF çekimi (ayrı onaylı paketle) açılabilir.

---

## 2. Dört FL-1 Pilot Havzasında Gerçek GloFAS v4 Smoke Testi (`1997–2025`)

Her pilot bbox içinde `0,05°` LISFLOOD grid taramasıyla gerçek ana akarsu hücresi belirlenip günlük `river_discharge` (`m³/s`) serisi edinildi (`1.835.505 B` / `1,7505 MiB`, `glofas_v4_pilot_smoke.npz` SHA-256 `194950af531271655c20a39b0359922d27629c2469296abdd2b7459c81620324`):

| Pilot Havza | GloFAS `0,05°` Grid (Enlem, Boylam) | Snap Mesafesi | Geçerli Gün (`1997–2025`) | Eksik (`1984–1996`) | Negatif | Ortalama (`m³/s`) | `P95` (`m³/s`) | Tepe (`m³/s`) & Tarih | Küçük Havza Çözünürlük Uyarısı |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | :-: |
| `pilot-01-western-black-sea` (Ezine Çayı, ~`340 km²`) | `41,9750, 33,9250` | `2,14 km` | `10.592` | `4.749` | `0` | `6,7683` | `14,63` | `40,88` (`2012-04-16`) | **EVET (`< 500 km²`)** |
| `pilot-02-meric-ergene` (Meriç, ~`27.250 km²`) | `41,6250, 26,5250` | `0,694 km` | `10.592` | `4.749` | `0` | `106,8414` | `312,33` | `1.192,99` (`2015-03-08`) | Hayır |
| `pilot-03-western-mediterranean` (Aksu, ~`3.650 km²`) | `36,8750, 30,8750` | `2,294 km` | `10.592` | `4.749` | `0` | `30,9478` | `76,80` | `362,92` (`2007-01-04`) | Hayır |
| `pilot-04-lower-seyhan` (Seyhan, ~`20.600 km²`, Holdout) | `36,7750, 35,1250` | `3,561 km` | `10.592` | `4.749` | `0` | `70,4137` | `142,22` | `424,60` (`2019-04-22`) | Hayır |

### Kritik Bilimsel Bulgular
1. **Zamansal Kapsam Dürüstlüğü:** Open-Meteo GloFAS v4 arşivi `1997-01-01` – `2025-12-31` (`29` yıl, `10.592` gün, `0` iç boşluk, `0` negatif değer) kapsar; `1984–1996` (`4.749` gün) `null` olarak gelmiş ve modellemede kesin biçimde dışlanmıştır. `1979–1996` dönemine erişim için doğrudan EWDS `version_5_0` politika kabulü gerekir.
2. **Çözünürlük ve Havza Ölçeği:** GloFAS v4 `0,05°` (~`25 km²`) hücresi, Meriç (`~27.250 km²`), Seyhan (`~20.600 km²`) ve Aksu (`~3.650 km²`) gibi büyük/orta nehir havzalarında tutarlı ana kol debisi üretirken, Bozkurt/Ezine Çayı (`~340 km²`) gibi dik küçük kıyı ani sel havzalarında kaba kalmaktadır (`small_catchment_glofas_resolution_warning=true`).
3. **Baraj ve Rezervuar Regülasyonu:** Seyhan (`pilot-04`) ve Meriç (`pilot-02`, Bulgaristan memba barajları) regüle havzalardır; GloFAS hidrolojik model debisi gerçek DSİ AGİ ölçümü yerine geçmez.
