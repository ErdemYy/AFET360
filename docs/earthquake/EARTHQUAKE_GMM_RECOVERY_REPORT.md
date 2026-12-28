# AFET360 — EQ-7R Yer Hareketi (GMM) Kurtarma Raporu (EQ-BE1)

- **Model:** Akkar, Sandıkkaya & Bommer (2014), *Bull. Earthquake Eng.* 12:359–387, Tablo 4 (`eq6.gmm.akkar_sandikkaya_bommer_2014_rjb.v1`)
- **Yoğunluk Ölçütü ve Birim:** `PGA` (`g`)
- **Zorunlu Mesafe Metriği:** `R_JB_KM` (Joyner–Boore mesafesi; `R_EPI_KM`, `R_RUP_KM` veya `R_HYPO_KM` yerine **asla** ikame edilmez)
- **Referans Zemin Koşulu:** Referans kaya `Vs30 = 800 m/s` (EC8 Site Class A)
- **Belirsizlik Ayrımı:** $\tau_{\ln} = 0.3264$ (olaylar arası), $\phi_{\ln} = 0.5940$ (olay içi), $\sigma_{\text{total},\ln} = \sqrt{\tau^2 + \phi^2}$ log-normal aleatorik standart sapmadır; $P_{16} / P_{84}$ yüzdelikleri güven aralığı (confidence interval) değil, log-normal yer hareketi dağılım yüzdelikleridir.

---

## 1. Eski EQ-6 Özetleri vs. EQ-7R Kalıcı Senaryoları

`.local/research/earthquake/eq6_scientific_studies_summary.json` içindeki eski 3 GMM örneği (`2017_bodrum_kos_asb14_rock` vb.) `INCOMPATIBLE_SCHEMA` ve `IDENTITY_MISMATCH` olarak sınıflandırılmıştır; çünkü güncel EQ-7R sözleşmesindeki `is_illustrative_parametric_distances` alanını ve kanonik EQ-7R kimliklerini taşımamaktadır. Bu eski özetler DB'ye yazılmamış, bunun yerine mevcut doğrulanmış `build_historical_gmm_scenario()` (Akkar et al., 2014) uygulaması üzerinden **`REPRODUCIBLE_LOCAL_RECOMPUTATION`** kapsamında `3` EQ-7R senaryosu üretilip `science.earthquake_hazard_research_records` tablosuna kalıcılaştırılmıştır.

**İçerik Özeti Doğrulaması:** `hazard_records` SHA-256 özeti (`80d51e9cab1f6832824a3f2aa60e572c9655560f772e088797e32f172d342224`) EQ-7R dondurulmuş kanıtıyla **%100 birebir eşleşmiştir**.

---

## 2. Kalıcılaştırılan 3 Yer Hareketi Senaryosu ve ESHM20 Metadata'sı

| Kayıt Türü | Anahtar (`record_key`) | Kaynak Kesiti | $M_w$ / Faylanma | Parametrik $R_{JB}$ | Bilimsel Durum |
| --- | --- | --- | --- | --- | --- |
| `GROUND_MOTION_SCENARIO` | `2017_bodrum_kos_asb14_illustrative_rock` | `eq4-mugla-offshore-lowmag-v2` | `6.6` / `NORMAL` | `15 km`, `30 km` (`Vs30=800 m/s`) | `ILLUSTRATIVE_REFERENCE_ROCK_SCENARIO` |
| `GROUND_MOTION_SCENARIO` | `2020_samos_izmir_asb14_illustrative_rock` | `eq2-aegean-v1` | `7.0` / `NORMAL` | `20 km`, `65 km` (`Vs30=800 m/s`) | `ILLUSTRATIVE_REFERENCE_ROCK_SCENARIO` |
| `GROUND_MOTION_SCENARIO` | `unverified_rupture_fail_closed` | `eq2-aegean-v1` | `6.5` / `NORMAL` | `rupture_geometry_verified=false` | `INSUFFICIENT_GROUND_MOTION_INPUTS` (fail-closed, tüm PGA `null`) |
| `HAZARD_DATASET` | `eshm20-main-datasets-v2021` | DataCite DOI `10.12686/eshm20-main-datasets` | — | `Vs30=800 m/s`, `raster_downloaded=false` | `METADATA_VERIFIED_STRICT_TLS` (`hazard.efehr.org` `BLOCKED_TLS_CHAIN`) |
| `HAZARD_CURVE_METADATA` | `eshm20-main-datasets-v2021:475` & `:2475` | `eq-aoi-aegean-v1` | — | `PGA (g)`, 50 yılda `%10` ve `%2` | `METADATA_CONTRACT_ONLY_NO_FABRICATED_PSHA` |

---

## 3. Bilimsel Sınırlar (Değişmez)

- Tüm GMM çıktıları **örnekleyici referans kaya senaryosudur (`ILLUSTRATIVE_REFERENCE_ROCK_SCENARIO`, `research_only = true`)**; ölçülmüş istasyon PGA'sı, mahalle/bina hasar riski veya gelecekteki kesin yer hareketi tahmini değildir.
- EFEHR portalı (`hazard.efehr.org`) sıkı TLS doğrulaması altında `BLOCKED_TLS_CHAIN` durumunu korur; TLS kapatılmamış, sayısal tehlike eğrisi veya raster uydurulmamıştır (EQ-BE3 kapsamı).
