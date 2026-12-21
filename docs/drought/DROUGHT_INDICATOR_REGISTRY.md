# AFET360 KuraklÄ±k ModÃ¼lÃ¼ â€” 16 Ä°ndeks ve Metodoloji Sicili

**Kod ReferansÄ±:** `apps/api/afet360_api/drought/indicator_registry.py` (`DROUGHT_INDICATOR_REGISTRY`, `DROUGHT_SEVERITY_SCHEMES`)  
**Ã–nemli SÄ±nÄ±r:** DROUGHT-0 aÅŸamasÄ±nda sabit/uydurma sayÄ±sal SPI veya SPEI sonucu Ã¼retilmemiÅŸtir (`computation_implemented_in_dr0=false`, `baseline_frozen=false`, `official_declaration_allowed=false`).

## KayÄ±tlÄ± 16 Ä°ndeks ve YÃ¶ntem Ailesi

| # | `indicator_id` | Pencere (Ay) | Birincil Kaynak / DOI | EriÅŸim Seviyesi | Temel SÄ±nÄ±rlama |
|---|---|---|---|---|---|
| 1 | `spi` | 1, 3, 6, 9, 12, 24 | McKee et al. (1993); WMO-No. 1090 (`library.wmo.int/idurl/4/39629`) | `METADATA` | SÄ±caklÄ±k/ET0 iÃ§ermez; kurak yazlarda `q > 0,5` sÄ±fÄ±r yaÄŸÄ±ÅŸ istikrarsÄ±zlÄ±ÄŸÄ± |
| 2 | `spei` | 1, 3, 6, 9, 12, 24 | Vicente-Serrano et al. (2010), `10.1175/2009JCLI2909.1` | `METADATA` | PET yÃ¶ntemine yÃ¼ksek duyarlÄ±lÄ±k; Ä±sÄ±nma trendi duraÄŸanlÄ±k ihlali |
| 3 | `scpdsi` | Sabit (~9â€“12) | Palmer (1965); Wells et al. (2004), `10.1175/1520-0442(2004)017<2335:ASPDSI>2.0.CO;2` | `METADATA` | Ã‡ok Ã¶lÃ§ekli deÄŸil; DoÄŸu Anadolu kar birikimi/erimesini ihmal eder |
| 4 | `ssmi` | 1, 3, 6 | Farahmand & AghaKouchak (2015), `10.1016/j.advwatres.2014.12.012` | `METADATA` | ERA5-Land sulamayÄ± iÃ§ermez; uydu yalnÄ±z 0â€“5 cm |
| 5 | `ssi` | 1, 3, 6, 12 | Vicente-Serrano et al. (2012), `10.1061/(ASCE)HE.1943-5584.0000433` | `METADATA` | Baraj/regÃ¼lasyon duraÄŸanlÄ±ÄŸÄ± bozar; DSÄ° verisi izin gerektirir |
| 6 | `sri` | 1, 3, 6, 12 | Shukla & Wood (2008), `10.1029/2007GL032487` | `METADATA` | YÃ¶nlendirilmemiÅŸ (unrouted) model akÄ±ÅŸÄ±; baraj iÃ§ermez |
| 7 | `vci` | Kompozit | Kogan (1995), `10.1016/0273-1177(95)00079-T` | `METADATA` | Bulut, hasat, yangÄ±n ve sulama karÄ±ÅŸtÄ±rÄ±cÄ±larÄ± |
| 8 | `tci` | Kompozit | Kogan (1995), `10.1016/0273-1177(95)00079-T` | `METADATA` | AÃ§Ä±k gÃ¶kyÃ¼zÃ¼ yanlÄ±lÄ±ÄŸÄ±; soÄŸuk daÄŸ ilkbaharÄ±nda geÃ§ersiz |
| 9 | `vhi` | Kompozit | Kogan (1997), `10.1175/1520-0477(1997)078<0621:GDWFS>2.0.CO;2` | `METADATA` | Enerji-kÄ±sÄ±tlÄ± bÃ¶lgelerde NDVIâ€“LST negatif korelasyon varsayÄ±mÄ± bozulur |
| 10 | `esi` | 1, 3 | Anderson et al. (2011), `10.1175/2010JCLI3812.1` | `METADATA` | KÄ±ÅŸÄ±n `PET -> 0` durumunda kararsÄ±z |
| 11 | `vpd` | AnlÄ±k/GÃ¼nlÃ¼k | Allen et al. (1998) FAO-56 (`fao.org/3/x0490e/x0490e00.htm`) | `METADATA` | YalnÄ±z atmosferik kurutma talebidir; toprak nemi kanÄ±tÄ± deÄŸildir |
| 12 | `flash_drought_family` | 2â€“6 hafta | Ford & Labosier (2017); Christian et al. (2019); Pendergrass et al. (2020), `10.1038/s41558-020-0709-0` | `METADATA` | Tek evrensel tanÄ±m yoktur; sÄ±cak/kuru gÃ¼n tek baÅŸÄ±na flash drought deÄŸildir |
| 13 | `fao56_penman_monteith_et0` | GÃ¼nlÃ¼k/AylÄ±k | Allen et al. (1998) FAO-56 | `METADATA` | Radyasyon, nem, rÃ¼zgÃ¢r gerektirir (GHCN'de yok) |
| 14 | `hargreaves_samani_pet` | GÃ¼nlÃ¼k/AylÄ±k | Hargreaves & Samani (1985), `10.13031/2013.26773` | `METADATA` | RÃ¼zgÃ¢r/nemi ihmal eder; Ä°Ã§ Anadolu'da dÃ¼ÅŸÃ¼k, Karadeniz'de yÃ¼ksek sapma |
| 15 | `thornthwaite_pet` | AylÄ±k | Thornthwaite (1948), `10.2307/210739` | `METADATA` | YarÄ±-kurak Ä±sÄ±nma duyarlÄ±lÄ±ÄŸÄ±nÄ± aÅŸÄ±rÄ± bÃ¼yÃ¼tÃ¼r; `T <= 0 Â°C` iÃ§in `PET=0` |
| 16 | `climatic_water_balance` | 1, 3, 6, 12 | Thornthwaite (1948); Vicente-Serrano et al. (2010) | `METADATA` | Atmosferik arzâ€“talep farkÄ±dÄ±r; gerÃ§ek toprak/havza depolamasÄ± deÄŸildir |


## DROUGHT-2 SPI Uygulama Kaydı (21 Aralık 2026)
- **Birincil Yöntem:** `wmo_spi_gamma_mle_mixed_q_v1.0` (SPI-1/3/6/9/12/24, 2 parametreli Gamma loc=0, karma sıfır olasılığı q, `TAIL_CLIP_EPS=1e-6`, keyfî [-3,3] sıkıştırması yok).
- **Ampirik Kıyas:** `gringorten_1963_empirical_spi_v1.0` (ayrı method_version; Gamma yerine sessizce ikame edilmez).
- **Epizot Yöntemi:** `mckee_1993_negative_run_reaching_neg1_v1.0` (`RESEARCH_INDICATOR_EPISODE`; kuyruk kırpma sınırı `min_spi_is_tail_clip_bound` ile işaretlenir).
