# AFET360 — AVALANCHE-5 Bilimsel Literatür ve Veri Ürün Kılavuzu Raporu

**Tarih:** 27 Aralık 2026 · **Yöntem Sürümü:** `av5.dynamic_triggers.v1` · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. Doğrulanmış Hakemli Literatür ve Veri Ürün Kaynakları

| Kimlik | Yazarlar & Yıl | Başlık | Doğrulanmış DOI | AV-5 Kapsamı | Türkiye Resmî Eşiği? |
| --- | --- | --- | --- | --- | --- |
| `schweizer_2003_rg` | Schweizer, Jamieson & Schneebeli (2003) | Snow avalanche formation (*Rev. Geophys.* 41(4)) | `10.1029/2002RG000123` | Yeni kar, rüzgâr taşınımı, ısınma ve yağmur-kar fiziksel mekanizmaları | `false` |
| `munoz_sabater_2021_essd` | Muñoz-Sabater et al. (2021) | ERA5-Land global reanalysis (*ESSD* 13, 4349–4383) | `10.5194/essd-13-4349-2021` | `0,1°` saatlik yeniden analiz, günlük sıfırlamalı akılar, tek katmanlı kar şeması | `false` |
| `cds_era5_land_hourly` | C3S / ECMWF (2019) | ERA5-Land hourly data from 1950 to present | `10.24381/cds.e2161bac` | 12 saatlik değişken (`t2m, d2m, u10, v10, tp, sf, sd, sde, rsn, smlt, snowc, sp`) | `false` |
| `mott_2018_feart` | Mott, Vionnet & Grünewald (2018) | Wind-Driven Coupling Processes (*Front. Earth Sci.* 6) | `10.3389/feart.2018.00197` | Rüzgârla kar taşınımı fiziği; kaba rüzgâr × Sx'in kütlesel taşınım olmadığı | `false` |
| `winstral_2002_jhm` | Winstral, Elder & Davis (2002) | Spatial Snow Modeling Using Terrain Parameters (*JHM* 3) | `10.1175/1525-7541(2002)003<0524:SSMOWR>2.0.CO;2` | Rüzgâr yönü (`from`) ile statik `Sx` upwind korunak eşleşmesi | `false` |
| `mitterer_2013_tc` | Mitterer & Schweizer (2013) | Wet-snow instabilities (*The Cryosphere* 7, 205–216) | `10.5194/tc-7-205-2013` | Ani ısınma, kar erimesi ve ıslak kar kararsızlığı bağlamı | `false` |
| `conway_1993_jg` | Conway & Raymond (1993) | Snow stability during rain (*J. Glaciol.* 39) | `10.3189/S0022143000016531` | Mevcut kar örtüsü (`SWE > 0`) üzerine yağmur infiltrasyonu | `false` |
| `techel_2020_nhess` | Techel, Müller & Schweizer (2020) | Snowpack stability and avalanche danger (*NHESS* 20) | `10.5194/nhess-20-1941-2020` | Meteorolojik gösterge ≠ kar paketi stabilitesi ≠ kalibre olasılık | `false` |

## 2. Bilimsel Sınırlar

- Yabancı çığ uyarı eşikleri (örn. EAWS / SLF / CAIC) Türkiye için doğrulanmış resmî eşik olarak kullanılmamıştır (`validated_as_official_turkiye_threshold = false`).
- Meteorolojik tetikleyici göstergesi gerçek çığ oluşumu kanıtı değildir (`dynamic_trigger_indicator_is_event_probability = false`, `snowpack_stability_validated = false`, `weak_layer_observed = false`).
