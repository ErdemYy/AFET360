# DROUGHT-2 â€” SPI Bilimsel ProtokolÃ¼ (`wmo_spi_gamma_mle_mixed_q_v1.0`)

Kapsam: yalnÄ±z `ERA5_LAND_MONTHLY_PRCP_1991_2020_V1` Ã¼rÃ¼nÃ¼ne Ã¶zgÃ¼ araÅŸtÄ±rma SPI'Ä±. Bu protokol resmÃ® kuraklÄ±k ilanÄ±, tahmin veya model doÄŸrulamasÄ± deÄŸildir.

## 1. Girdi ve birim
- Kaynak: ERA5-Land aylÄ±k ortalama (`tp`, birim `m`, aylÄ±k ortalama gÃ¼nlÃ¼k birikim). AylÄ±k toplam: `tp Ã— (ayÄ±n gÃ¼n sayÄ±sÄ±) Ã— 1000` â†’ `mm/ay` (artÄ±k yÄ±l dahil).
- PaketlenmiÅŸ (CF `scale_factor`/`add_offset`) veri yok; `_FillValue = NaN`. Eksik ay `0` ile doldurulmaz.
- DÃ¶nemler: warm-up 1989â€“1990 (24 ay, yalnÄ±z kayan pencere baÄŸlamÄ±; SPI deÄŸeri Ã¼retilmez), referans 1991â€“2020 (360 ay, fitting), deÄŸerlendirme 2021â€“2025 (60 ay).

## 2. Kayan toplam
SPI-k penceresi iÃ§in k ardÄ±ÅŸÄ±k ayÄ±n tamamÄ± geÃ§erli ve negatif olmayan olmalÄ±dÄ±r; aksi halde sonuÃ§ `NaN`. SPI-24 iÃ§in Ocak 1991 penceresi Å�ubat 1989'dan baÅŸlar (warm-up).

## 3. Ä°statistiksel model
Takvim ayÄ±na Ã¶zgÃ¼ (12 ayrÄ± fit), hÃ¼cre ve pencere baÅŸÄ±na:
- `q = P(x = 0)` = referans Ã¶rneklemindeki sÄ±fÄ±r oranÄ± (epsilon yaÄŸÄ±ÅŸla ikame edilmez).
- Pozitif Ã¶rnekler iÃ§in 2 parametreli Gamma (`loc = 0`): Thom (1958) baÅŸlangÄ±cÄ± + Newtonâ€“Raphson MLE (`ln Î± âˆ’ Ïˆ(Î±) = ln xÌ„ âˆ’ mean(ln x)`).
- Karma CDF: `H(x) = q + (1 âˆ’ q)Â·G(x; Î±, Î²)`; `SPI = Î¦â�»Â¹(H)`.
- Uygunluk: en az 24 geÃ§erli referans Ã¶rneÄŸi, en az 10 pozitif Ã¶rnek, sÄ±fÄ±r olmayan varyans, negatif yaÄŸÄ±ÅŸ yok. Aksi halde `WITHHELD_INVALID_FIT` (alternatif sonuÃ§ sessizce konmaz).
- Kuyruk: `H`, `[1e-6, 1 âˆ’ 1e-6]` aralÄ±ÄŸÄ±na kÄ±rpÄ±lÄ±r. KÄ±rpÄ±lan Ã¶rnek sayÄ±sÄ± raporlanÄ±r; orijinal `H` saklanÄ±r. `[-3, 3]` gibi keyfÃ® sÄ±nÄ±r yoktur. KÄ±rpma sÄ±nÄ±rÄ± `|SPI| = 4.7534`'tÃ¼r; bu deÄŸere ulaÅŸan SPI "sÄ±nÄ±r" anlamÄ±na gelir, bÃ¼yÃ¼klÃ¼k Ã¶lÃ§Ã¼sÃ¼ deÄŸildir.
- DaÄŸÄ±lÄ±m uygunluÄŸu: Gringorten (1963) Ã§izim konumu `(sÄ±ra âˆ’ 0,44)/(N + 0,12)`, eÅŸitlikte deterministik ortalama sÄ±ra. Parametre aynÄ± Ã¶rnekten tahmin edildiÄŸi iÃ§in standart KS p-deÄŸeri geÃ§erli sayÄ±lmaz; yalnÄ±z maksimum sapma / RMSE tanÄ±lamasÄ± raporlanÄ±r.
- SÄ±fÄ±r yaÄŸÄ±ÅŸ ve eksik veri ayrÄ±dÄ±r; `NULL â‰  kuraklÄ±k yok` (`UNCLASSIFIED_INSUFFICIENT_DATA`).

## 4. SÄ±zÄ±ntÄ±sÄ±z deÄŸerlendirme
Parametreler yalnÄ±z referans dÃ¶nemi pencere bitiÅŸlerinden fit edilir. 2021â€“2025 yalnÄ±z dondurulmuÅŸ parametrelerle uygulanÄ±r (`OUT_OF_REFERENCE_APPLICATION`); 1991â€“2020 deÄŸerleri `IN_SAMPLE_CLIMATOLOGY`'dir. Bu ayrÄ±m ileri-bakÄ±ÅŸ sÄ±zÄ±ntÄ±sÄ± deÄŸil, normal tarihsel bilgi kullanÄ±mÄ±dÄ±r; ancak Ã¶rtÃ¼ÅŸen pencereler baÄŸÄ±msÄ±z gÃ¶zlem sayÄ±lmaz. Bu sonuÃ§lar tahmin doÄŸrulamasÄ± veya ML test baÅŸarÄ±sÄ± deÄŸildir.

## 5. Å�iddet sÄ±nÄ±flarÄ± (araÅŸtÄ±rma, McKee ve diÄŸ. 1993 / WMO tarzÄ±)
`â‰¥ 2,0` aÅŸÄ±rÄ± Ä±slak; `[1,5; 2,0)` Ã§ok Ä±slak; `[1,0; 1,5)` orta Ä±slak; `(âˆ’1,0; 1,0)` normale yakÄ±n; `(âˆ’1,5; âˆ’1,0]` orta kurak; `(âˆ’2,0; âˆ’1,5]` Ã§ok kurak; `â‰¤ âˆ’2,0` aÅŸÄ±rÄ± kurak. SÄ±nÄ±rlar karÅŸÄ±lÄ±klÄ± dÄ±ÅŸlayÄ±cÄ±dÄ±r. Bunlar resmÃ® ulusal ilan, zarar kararÄ±, yangÄ±n riski veya iÃ§me suyu kÄ±sÄ±tÄ± deÄŸildir.

## 6. Epizot (`mckee_1993_negative_run_reaching_neg1_v1`)
ArdÄ±ÅŸÄ±k negatif SPI dizisi, en az bir ayda `SPI â‰¤ âˆ’1` iÃ§eriyorsa araÅŸtÄ±rma gÃ¶stergesi epizotu (`RESEARCH_INDICATOR_EPISODE`) olur. Eksik ay diziyi bÃ¶ler (devam varsayÄ±lmaz). Sol/saÄŸ sansÃ¼r, kesinti, toparlanma ve kuyruk-kÄ±rpÄ±lan ay sayÄ±sÄ± kaydedilir. HÃ¼cre, il, havza ve ulusal epizotlar ayrÄ± birimlerdir; hÃ¼cre epizot sayÄ±sÄ± baÄŸÄ±msÄ±z afet sayÄ±sÄ± deÄŸildir.

## 7. MekÃ¢nsal Ã¶zetler
- `CELL_SPI_AREA_WEIGHTED_SUMMARY`: hÃ¼cre SPI'larÄ±nÄ±n alan aÄŸÄ±rlÄ±klÄ± Ã¶zeti.
- `AGGREGATED_PRECIPITATION_SPI`: Ã¶nce bÃ¶lgesel aylÄ±k yaÄŸÄ±ÅŸ serisi, sonra ayrÄ± SPI fit'i. Ä°kisi aynÄ± bilimsel deÄŸiÅŸken deÄŸildir.
- Ä°ki payda: toplam hedef alan ve geÃ§erli veri alanÄ±.

## 8. Bilinen sÄ±nÄ±rlamalar
30 yÄ±llÄ±k Ã¶rneklem kuyruk (Ã¶zellikle SPI â‰¤ âˆ’2) belirsizliÄŸini bÃ¼yÃ¼tÃ¼r; yÃ¼ksek SPI-12/24 bÃ¼yÃ¼klÃ¼kleri kuyruk kÄ±rpmasÄ±na dayanabilir. Tek Ã¼rÃ¼n (ERA5-Land) yeniden analizidir; baÄŸÄ±msÄ±z doÄŸrulama bu fazda yapÄ±lmadÄ± (CHIRPS/GPCC `NOT_ACQUIRED`).


## DROUGHT-2R Revizyonu (wmo_spi_gamma_mle_mixed_q_v2.0, 21 Aralık 2026)
- Newton-Raphson yakınsaması artık mutlak artık (<=1e-8), adım boyutu (<=1e-10) ve max_iter ile denetlenir; incomplete gamma yakınsamama/nonfinite durumlarında sessiz 0 yerine NaN döner.
- Alt ve üst kuyruk kırpması ayrı raporlanır; izole scipy==1.15.2 sayısal QA geçti (max_spi_abs_diff = 1,05e-10).
