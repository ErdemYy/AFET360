# DROUGHT-3 â€” ET0/PET, Ä°klimsel Su Dengesi ve SPEI PlanÄ± (Ã–neri)

StatÃ¼: Ã¶neri; kullanÄ±cÄ± onayÄ± olmadan baÅŸlatÄ±lmaz.

## Ã–nkoÅŸullar (DROUGHT-2'den)
- `ERA5_LAND_MONTHLY_PRCP_1991_2020_V1` yaÄŸÄ±ÅŸ baseline'Ä± ve SPI altyapÄ±sÄ± (Gamma fit, `q`, kuyruk muhasebesi) yeniden kullanÄ±lÄ±r.
- SPEI iÃ§in `P âˆ’ PET` negatif olabilir; Gamma uygun deÄŸildir. Log-lojistik (Vicente-Serrano ve diÄŸ. 2010) veya kaynakla doÄŸrulanmÄ±ÅŸ alternatif daÄŸÄ±lÄ±m gerekir; yÃ¶ntem sÃ¼rÃ¼mÃ¼ ayrÄ± tutulur.

## Veri ihtiyacÄ± (ERA5-Land aylÄ±k Grup B)
`2m_dewpoint_temperature`, `surface_pressure`, `10m_u/v_component_of_wind`, `surface_solar_radiation_downwards`, `surface_net_solar_radiation`, `surface_net_thermal_radiation`, `total_evaporation`, `potential_evaporation`. `2m_temperature` DROUGHT-1'de mevcut.

## Bilimsel kararlar
1. ET0 yÃ¶ntemi: FAO-56 Penmanâ€“Monteith (tam girdiyle) birincil; Hargreavesâ€“Samani ve Thornthwaite yalnÄ±z girdi eksikliÄŸinde, ayrÄ± `method_version` ile.
2. ERA5-Land `potential_evaporation` FAO-56 ET0 deÄŸildir; ayrÄ± deÄŸiÅŸken olarak kalÄ±r.
3. AylÄ±k ortalama girdilerden hesaplanan ET0, gÃ¼nlÃ¼k hesabÄ±n aylÄ±k toplamÄ± deÄŸildir; sÄ±nÄ±rlama olarak belgelenir. MÃ¼mkÃ¼nse gÃ¼nlÃ¼k ERA5 (MET-3) ile kÃ¼Ã§Ã¼k karÅŸÄ±laÅŸtÄ±rma pilotu.
4. RÃ¼zgÃ¢r: aylÄ±k ortalama U/V vektÃ¶r bÃ¼yÃ¼klÃ¼ÄŸÃ¼, ortalama skaler hÄ±z deÄŸildir.
5. Radyasyon: J/mÂ², J/mÂ²/gÃ¼n, W/mÂ², MJ/mÂ²/gÃ¼n birimleri ayrÄ± tutulur; `total_evaporation` iÅŸaret kuralÄ± doÄŸrulanÄ±r.
6. SPEI iÃ§in eÅŸleÅŸen P ve PET zaman kapsamÄ± ayrÄ±ca denetlenir; baseline MET-3'ten ayrÄ±dÄ±r.

## BÃ¼tÃ§e Ã¶nerisi
Grup B, 444 ay Ã— ~9 deÄŸiÅŸken. DROUGHT-1 yaÄŸÄ±ÅŸ/sÄ±caklÄ±k paketleri toplam yaklaÅŸÄ±k 20,8 MiB olduÄŸundan Grup B iÃ§in tahmini ~90â€“110 MiB (garanti deÄŸil; metadata/Ã¶n boyut doÄŸrulamasÄ± ÅŸart). Ã–nerilen Ã¼st sÄ±nÄ±r 250 MiB, tek aktif CDS isteÄŸi, 50 MiB smoke kapÄ±sÄ±. Ham veri Git dÄ±ÅŸÄ±nda.

## Ã‡Ä±ktÄ±lar
PET/ET0 hÃ¼cre dizileri, iklimsel su dengesi, SPEI-1/3/6/9/12/24 adequacy ve yeniden hesap, SPI ile SPEI ayrÄ±ÅŸma analizi, il/havza Ã¶zetleri, `dr_0004_*` additive migration ve salt okunur API.


## DROUGHT-2R Sonrası Güncellenmiş Bilimsel Kapılar (21 Aralık 2026)
1. **Known-Issue Guard Zorunluluğu:** ERA5-Land Grup B birikimli değişkenleri (ssrd, ssr, str, e, pev) 2022-09..2024-02 aralığında doğrudan monthly_averaged_reanalysis ile çekilemez; source_issues.py kapısından geçirilerek 00:00 UTC (monthly_averaged_reanalysis_by_hour_of_day) ile edinilmelidir.
2. **ERA5-Land PEV ? FAO-56 ET0:** ERA5-Land potential_evaporation (açık su / tarım yüzeyi model potansiyel buharlaşması) FAO-56 referans çim ET0 değildir; aynı değişken olarak etiketlenemez.
3. **Günlük vs Aylık ET0 ve Rüzgâr Sınırı:** Aylık ortalama U/V rüzgâr bileşenlerinden skaler rüzgâr hızı türetilmez; aylık ortalama girdilerden üretilen yaklaşık ET0, günlük Tmax/Tmin/radyasyon ile hesaplanan günlük FAO-56 ET0'nun aylık toplamı gibi sunulamaz.
4. **Log-Lojistik SPEI & Gerçek Parametre Artifactları:** Negatif su dengesi (P - ET0) için 3 parametreli Log-lojistik fit + izole SciPy sayısal QA + referans/değerlendirme hash ayrımı zorunludur.
5. **Yeniden Değerlendirilen Bütçe:** 18 aylık 00 UTC ek onarım paketleri dahil Grup B (~9 değişken, 444 ay) için önerilen üst sınır 250 MiB (50 MiB smoke kapısı, tek aktif CDS isteği). DROUGHT-3 bu görevde başlatılmamıştır.
