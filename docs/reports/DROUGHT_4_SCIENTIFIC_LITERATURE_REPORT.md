# AFET360 — DROUGHT-4 Bilimsel Literatür ve Resmî Kaynak İnceleme Raporu

**Faz:** DROUGHT-4  
**İnceleme Tarihi:** 2026-12-24  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

> [!IMPORTANT]
> Her kaynak için gerçek erişim düzeyi (`official_web_documentation`, `abstract_and_metadata`) açıkça belirtilmiştir; özet/metaveri erişimi tam metin okuma olarak sunulmamıştır.

---

## 1. İncelenen Birincil Kaynaklar

| # | Kaynak / Yayın | URL / DOI | Erişim Kapsamı | Lisans / Koşul | DROUGHT-4 Tasarım Etkisi |
|---|---|---|---|---|---|
| 1 | **ECMWF ERA5-Land Data Documentation (H-TESSEL 4-Katmanlı Toprak Modeli).** | https://confluence.ecmwf.int/spaces/CKB/pages/140385202/ERA5-Land%2Bdata%2Bdocumentation | `official_web_documentation` | Copernicus License (CC-BY 4.0 uyumlu) | `swvl1` (0–7 cm), `swvl2` (7–28 cm), `swvl3` (28–100 cm), `swvl4` (100–289 cm) kalınlıkları, durum değişkeni (state) doğası, toplam sıvı+buz su temsili, doğrudan toprak nemi asimilasyonu olmaması ve 2022-09..2024-02 birikimli akı hatasından **etkilenmemesi** doğrulandı. |
| 2 | **Copernicus CDS — `reanalysis-era5-land-monthly-means` ve `satellite-soil-moisture`.** | https://cds.climate.copernicus.eu/datasets/reanalysis-era5-land-monthly-means | `official_web_documentation` | Copernicus C3S Lisansı | Grup C durum değişkenleri (`swvl1..4`, `stl1`, `snowc`) ve ESA CCI/C3S COMBINED aylık yüzey toprak nemi pilotu erişim sözleşmesi doğrulandı. |
| 3 | **Hao, Z., & AghaKouchak, A. (2014).** *A Nonparametric Multivariate Multi-Index Drought Monitoring Framework.* Journal of Hydrometeorology, 15(1), 89–101. | DOI: `10.1175/JHM-D-12-0160.1` | `abstract_and_metadata` + yöntem formülasyonu | AMS akademik yayın | Parametrik olmayan ampirik Gringorten plotting position $(r - 0,44)/(N + 0,12)$ ve standart normal ters dönüşüm ($\Phi^{-1}$) ile SSMI/SSI çerçevesi benimsendi. |
| 4 | **ESA CCI Soil Moisture (ACTIVE, PASSIVE, COMBINED) Ürün Dokümantasyonu (Dorigo et al. 2017; Gruber et al. 2019).** | https://esa-soilmoisture-cci.org/ (DOI: `10.1016/j.rse.2017.07.001`) | `official_web_documentation` | ESA / C3S Açık Lisans | COMBINED ürünün top ~2–5 cm yüzey nemi ölçtüğü (0–100 cm kök bölgesi olmadığı) ve GLDAS-Noah yeniden ölçeklendirme etkisinin bağımsızlık sınırı oluşturduğu belgelendi. |
| 5 | **NASA SMAP L3 (`SPL3SMP`, 36 km) & L4 (`SPL4SMGP`, 9 km 0–100 cm) ve NSIDC Kullanıcı Kılavuzları.** | https://nsidc.org/data/smap | `official_web_documentation` | NASA Earthdata Açık Veri (kimlik doğrulama zorunlu) | SMAP L4 0–100 cm kök bölgesinin doğrudan uydu ölçümü değil, GEOS Catchment LSM + EnKF veri asimilasyonu çıktısı olduğu doğrulandı. Yerel Earthdata kimliği olmadığından `AUTH_REQUIRED / NOT_ACQUIRED`. |
| 6 | **ISMN (International Soil Moisture Network) Erişim Politikası.** | https://ismn.earth/ | `official_web_documentation` | Kayıt/onay gerektiren akademik ağ | Türkiye in-situ toprak nemi istasyon ağı bu fazda edinilmemiştir (`NOT_ACQUIRED`); ERA5-Land istasyon gözlemi olarak sunulmaz. |
| 7 | **JRC European Drought Observatory (EDO) — Soil Moisture Anomaly & Combined Drought Indicator.** | https://edo.jrc.ec.europa.eu/ | `official_web_documentation` | Avrupa Komisyonu kamu dokümantasyonu | Toprak nemi anomalisi, yüzdelik eşikleri (`P20`/`P10`/`P5`) ve meteorolojik→tarımsal kuraklık gecikme çerçevesi incelendi. |
| 8 | **Allen et al. (1998) FAO-56 — Toprak Suyu Kullanılabilirliği (TAW/RAW/FC/PWP).** | https://www.fao.org/4/x0490e/x0490e00.htm | `official_web_documentation` | FAO teknik rehber | Bitki tarafından kullanılabilir su (PAW/RAW) için toprağa özgü tarla kapasitesi (FC) ve solma noktası (PWP) gerektiği; ulusal tek sabit kullanılamayacağı teyit edildi. |
| 9 | **T.C. MGM / Tarım ve Orman Bakanlığı Tarımsal Kuraklık Yayınları.** | https://www.mgm.gov.tr/ | `official_web_documentation` | T.C. resmî yayını | Araştırma yüzdelik sınıflarının resmî MGM tarımsal kuraklık ilanı olmadığı kuralı korundu. |
