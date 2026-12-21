# AFET360 Kuraklık Modülü — 16 İndeks ve Metodoloji Sicili

**Kod Referansı:** `apps/api/afet360_api/drought/indicator_registry.py` (`DROUGHT_INDICATOR_REGISTRY`, `DROUGHT_SEVERITY_SCHEMES`)  
**Önemli Sınır:** DROUGHT-0 aşamasında sabit/uydurma sayısal SPI veya SPEI sonucu üretilmemiştir (`computation_implemented_in_dr0=false`, `baseline_frozen=false`, `official_declaration_allowed=false`).

## Kayıtlı 16 İndeks ve Yöntem Ailesi

| # | `indicator_id` | Pencere (Ay) | Birincil Kaynak / DOI | Erişim Seviyesi | Temel Sınırlama |
|---|---|---|---|---|---|
| 1 | `spi` | 1, 3, 6, 9, 12, 24 | McKee et al. (1993); WMO-No. 1090 (`library.wmo.int/idurl/4/39629`) | `METADATA` | Sıcaklık/ET0 içermez; kurak yazlarda `q > 0,5` sıfır yağış istikrarsızlığı |
| 2 | `spei` | 1, 3, 6, 9, 12, 24 | Vicente-Serrano et al. (2010), `10.1175/2009JCLI2909.1` | `METADATA` | PET yöntemine yüksek duyarlılık; ısınma trendi durağanlık ihlali |
| 3 | `scpdsi` | Sabit (~9–12) | Palmer (1965); Wells et al. (2004), `10.1175/1520-0442(2004)017<2335:ASPDSI>2.0.CO;2` | `METADATA` | Çok ölçekli değil; Doğu Anadolu kar birikimi/erimesini ihmal eder |
| 4 | `ssmi` | 1, 3, 6 | Farahmand & AghaKouchak (2015), `10.1016/j.advwatres.2014.12.012` | `METADATA` | ERA5-Land sulamayı içermez; uydu yalnız 0–5 cm |
| 5 | `ssi` | 1, 3, 6, 12 | Vicente-Serrano et al. (2012), `10.1061/(ASCE)HE.1943-5584.0000433` | `METADATA` | Baraj/regülasyon durağanlığı bozar; DSİ verisi izin gerektirir |
| 6 | `sri` | 1, 3, 6, 12 | Shukla & Wood (2008), `10.1029/2007GL032487` | `METADATA` | Yönlendirilmemiş (unrouted) model akışı; baraj içermez |
| 7 | `vci` | Kompozit | Kogan (1995), `10.1016/0273-1177(95)00079-T` | `METADATA` | Bulut, hasat, yangın ve sulama karıştırıcıları |
| 8 | `tci` | Kompozit | Kogan (1995), `10.1016/0273-1177(95)00079-T` | `METADATA` | Açık gökyüzü yanlılığı; soğuk dağ ilkbaharında geçersiz |
| 9 | `vhi` | Kompozit | Kogan (1997), `10.1175/1520-0477(1997)078<0621:GDWFS>2.0.CO;2` | `METADATA` | Enerji-kısıtlı bölgelerde NDVI–LST negatif korelasyon varsayımı bozulur |
| 10 | `esi` | 1, 3 | Anderson et al. (2011), `10.1175/2010JCLI3812.1` | `METADATA` | Kışın `PET -> 0` durumunda kararsız |
| 11 | `vpd` | Anlık/Günlük | Allen et al. (1998) FAO-56 (`fao.org/3/x0490e/x0490e00.htm`) | `METADATA` | Yalnız atmosferik kurutma talebidir; toprak nemi kanıtı değildir |
| 12 | `flash_drought_family` | 2–6 hafta | Ford & Labosier (2017); Christian et al. (2019); Pendergrass et al. (2020), `10.1038/s41558-020-0709-0` | `METADATA` | Tek evrensel tanım yoktur; sıcak/kuru gün tek başına flash drought değildir |
| 13 | `fao56_penman_monteith_et0` | Günlük/Aylık | Allen et al. (1998) FAO-56 | `METADATA` | Radyasyon, nem, rüzgâr gerektirir (GHCN'de yok) |
| 14 | `hargreaves_samani_pet` | Günlük/Aylık | Hargreaves & Samani (1985), `10.13031/2013.26773` | `METADATA` | Rüzgâr/nemi ihmal eder; İç Anadolu'da düşük, Karadeniz'de yüksek sapma |
| 15 | `thornthwaite_pet` | Aylık | Thornthwaite (1948), `10.2307/210739` | `METADATA` | Yarı-kurak ısınma duyarlılığını aşırı büyütür; `T <= 0 °C` için `PET=0` |
| 16 | `climatic_water_balance` | 1, 3, 6, 12 | Thornthwaite (1948); Vicente-Serrano et al. (2010) | `METADATA` | Atmosferik arz–talep farkıdır; gerçek toprak/havza depolaması değildir |


## DROUGHT-2 SPI Uygulama Kayd� (21 Aral�k 2026)
- **Birincil Y�ntem:** `wmo_spi_gamma_mle_mixed_q_v1.0` (SPI-1/3/6/9/12/24, 2 parametreli Gamma loc=0, karma s�f�r olas�l��� q, `TAIL_CLIP_EPS=1e-6`, keyf� [-3,3] s�k��t�rmas� yok).
- **Ampirik K�yas:** `gringorten_1963_empirical_spi_v1.0` (ayr� method_version; Gamma yerine sessizce ikame edilmez).
- **Epizot Y�ntemi:** `mckee_1993_negative_run_reaching_neg1_v1.0` (`RESEARCH_INDICATOR_EPISODE`; kuyruk k�rpma s�n�r� `min_spi_is_tail_clip_bound` ile i�aretlenir).
