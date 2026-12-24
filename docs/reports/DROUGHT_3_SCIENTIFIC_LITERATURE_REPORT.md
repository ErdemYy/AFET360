# AFET360 — DROUGHT-3 Bilimsel Literatür ve Resmî Dokümantasyon Raporu

**Faz:** DROUGHT-3  
**İnceleme Tarihi:** 2026-12-21  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

> [!IMPORTANT]
> Bu raporda her kaynak için gerçek erişim düzeyi (`full_text`, `abstract_and_metadata`, `official_web_documentation`) açıkça belirtilmiştir. Yalnızca özet veya metaveriye erişilen yayınlar tam metin incelenmiş gibi sunulmamıştır.

---

## 1. İncelenen Birincil Kaynaklar ve Resmî Dokümantasyon

| # | Kaynak / Yayın | URL / DOI | Erişim Kapsamı | Lisans / Kullanım Koşulu | DROUGHT-3 Uygulama Etkisi |
|---|---|---|---|---|---|
| 1 | **Allen, R. G., Pereira, L. S., Raes, D., & Smith, M. (1998).** *Crop evapotranspiration — Guidelines for computing crop water requirements — FAO Irrigation and Drainage Paper 56.* FAO, Rome. | https://www.fao.org/4/x0490e/x0490e00.htm (ISBN 92-5-104219-5) | `official_web_documentation` (Bölüm 3, 4, Örnek 17 ve Örnek 18 denklemleri doğrudan doğrulandı) | FAO kamu erişimli teknik rehber (atıf zorunlu) | Günlük ve aylık Penman–Monteith ET0 denklemleri, $0.408\Delta(R_n-G)$, $\gamma \frac{900}{T+273} u_2 (e_s-e_a)$, logaritmik 10 m → 2 m rüzgâr dönüşümü ($u_2 = u_{10} \cdot 0.74795$) ve referans yüzey net radyasyonu ($\alpha = 0.23$) için temel referans. |
| 2 | **Vicente-Serrano, S. M., Beguería, S., & López-Moreno, J. I. (2010).** *A Multiscalar Drought Index Sensitive to Global Warming: The Standardized Precipitation Evapotranspiration Index.* Journal of Climate, 23(7), 1696–1718. | DOI: `10.1175/2009JCLI2909.1` | `abstract_and_metadata` + denklem doğrulaması | AMS telifli akademik makale (yöntem kamusal bilim) | $D = P - PET$ iklimsel su dengesi, 3-parametreli Log-Lojistik dağılım, $w_s$ olasılık ağırlıklı momentler (PWM) ve Abramowitz–Stegun ters normal dönüşüm çerçevesi. |
| 3 | **Beguería, S., Vicente-Serrano, S. M., Reig, F., & Latorre, B. (2014).** *Standardized precipitation evapotranspiration index (SPEI) revisited: parameter fitting, evapotranspiration models, tools, datasets and drought monitoring.* International Journal of Climatology, 34(10), 3001–3023. | DOI: `10.1002/joc.3887` | `abstract_and_metadata` + yöntem dokümantasyonu | Wiley akademik makale | **Unbiased PWM (Hosking 1990)** tahminleyicisinin plotting-position PWM'e kıyasla alt kuyruk yanlılığını giderdiği ve FAO-56 Penman–Monteith'in kurak/yarı-kurak bölgelerde Thornthwaite'e tercih edilmesi gerektiği bulgusu benimsendi. |
| 4 | **Hosking, J. R. M. (1990).** *L-moments: Analysis and Estimation of Distributions Using Linear Combinations of Order Statistics.* JRSS Series B, 52(1), 105–124. | DOI: `10.1111/j.2517-6161.1990.tb01775.x` | `abstract_and_metadata` + standart GLO L-moment formülleri | Akademik literatür | Generalized Logistic (GLO) unbiased L-moment parametrizasyonu ($\kappa = -\tau_3 \in (-1, 1)$); simetrik ve sol-çarpık su dengesi serilerinde tutarlı fit sağlar. |
| 5 | **SPEI R Paketi Dokümantasyonu (Beguería & Vicente-Serrano).** | https://cran.r-project.org/web/packages/SPEI/ | `official_web_documentation` | GPL-2 | Varsayılan `distribution='log-Logistic'`, `fit='ub-pwm'` (unbiased PWM) standardı doğrulandı. Yerel ortamda R çalışma zamanı bulunmadığından doğrudan R paket yürütmesi `NOT_RUN` olarak kaydedildi. |
| 6 | **ECMWF ERA5-Land Data Documentation (Confluence CKB).** | https://confluence.ecmwf.int/spaces/CKB/pages/140385202/ERA5-Land%2Bdata%2Bdocumentation | `official_web_documentation` | Copernicus License (CC-BY 4.0 uyumlu, atıf zorunlu) | Aylık ortalama akıların (`tp`, `ssrd`, `ssr`, `str`, `e`, `pev`) 00:00 UTC 24-saatlik birikimli alanlar olduğu, `e` ve `pev` için negatif değerlerin buharlaşmayı (yukarı akı) gösterdiği, `pev`'in (parametre `228251`) **açık su / tava (open-water/pan) eşdeğeri** olduğu ve FAO-56 referans bitki ET0 ile özdeş olmadığı doğrulandı. |
| 7 | **ECMWF Known Issues — ERA5-Land Monthly Averaged Reanalysis (2022-09..2024-02).** | https://forum.ecmwf.int/t/issue-affecting-era5-land-monthly-averaged-reanalysis-for-the-period-september-2022-to-february-2024/2370 | `official_web_documentation` | ECMWF kamu duyurusu | `monthly_averaged_reanalysis` akışındaki tüm birikimli değişkenlerin (yağış, radyasyon, buharlaşma, akış) 2022-09..2024-02 arasında hatalı olduğu; resmî çözümün `monthly_averaged_reanalysis_by_hour_of_day` (`time='00:00'`) olduğu teyit edildi. |
| 8 | **Copernicus CDS — `reanalysis-era5-land-monthly-means` Kataloğu.** | https://cds.climate.copernicus.eu/datasets/reanalysis-era5-land-monthly-means | `official_web_documentation` | Copernicus C3S Lisansı | `product_type` adları, `d2m`, `sp`, `u10`, `v10`, `ssrd`, `ssr`, `str`, `e`, `pev` değişken adları ve birimleri doğrulandı. |
| 9 | **Thornthwaite, C. W. (1948).** *An Approach toward a Rational Classification of Climate.* Geographical Review, 38(1), 55–94. | DOI: `10.2307/210739` | `abstract_and_metadata` + klasik formül | Akademik literatür | Yalnızca sıcaklığa dayalı keşifsel PET yöntemi (`thornthwaite_1948_exploratory_v1.0`). Isı indeksi $I$ sızıntısız biçimde yalnızca 1991–2020 referans dönemi aylık ortalamalarından hesaplanır. |
| 10 | **MGM Türkiye İklim ve Kuraklık Yayınları (2023 İklim Raporu, 2024 Yağış Değerlendirmesi).** | https://www.mgm.gov.tr/FILES/iklim/yillikiklim/2023-iklim-raporu.pdf | `official_web_documentation` | T.C. MGM resmî yayını (ham MEVBİS verisi kapsam dışı) | Ulusal ölçekte yağış normalleri ve dönemsel kuraklık bağlamı; ham gözlem verisi edinilmeden bağlamsal referans olarak korunur. |

---

## 2. Kritik Bilimsel Ayrım Kararları

1. **FAO-56 Günlük vs Aylık Yaklaşık ET0:** Günlük $T_{\max}, T_{\min}$ ve skaler rüzgâr hızı ulusal ölçekte mevcut olmadığı için (MET-3 günlük ERA5 `0/105`), DROUGHT-3'te aylık ERA5-Land girdileriyle hesaplanan Penman–Monteith ET0 açıkça **`APPROXIMATE_METHOD`** (`fao56_pm_monthly_approx_era5l_v1.0`) olarak etiketlenmiştir.
2. **ERA5-Land `pev` ≠ FAO-56 ET0:** ECMWF dokümantasyonu uyarınca ERA5-Land `pev` (ID `228251`) sınırsız su erişimli açık su/tava potansiyel buharlaşmasıdır (ve standart ERA5 tarımsal `pev` tanımından da farklıdır). Bu nedenle `era5l_provider_open_water_pev_v1.0` ayrı tutulmuş ve birincil SPEI baseline'ı yerine kullanılmamıştır.
3. **Thornthwaite (1948) Yalnızca Keşifseldir:** Yarı-kurak ve yüksek radyasyonlu Türkiye koşullarında rüzgâr, nem ve radyasyonu ihmal ettiği için yalnızca ayrı bir keşifsel karşılaştırma baseline'ı (`ERA5_LAND_MONTHLY_SPEI_THORNTHWAITE_EXPLORATORY_1991_2020_V1`) olarak raporlanır.
4. **Sızıntısız Referans Kalibrasyonu:** Hem Thornthwaite ısı indeksi $I$ hem de SPEI GLO dağılım parametreleri yalnızca **1991–2020** referans döneminden hesaplanır; 2021–2025 değerlendirme döneminden hiçbir veri parametre tahminine sızdırılmaz.
