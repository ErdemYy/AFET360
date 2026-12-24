# AFET360 — DROUGHT-6 Hidrolojik Kuraklık, Kar Depolama ve Yeraltı Suyu Araştırma Planı

- **Durum:** `PLANNED_NOT_STARTED` (Kullanıcı açık onayı olmadan başlatılmayacaktır).
- **Önkoşul:** `DROUGHT-5` PR #37 incelemesi ve onayı.

## 1. Kapsam (Onaylandığında)

1. **Yüzey ve Yeraltı Akışı (Runoff):** ERA5-Land Grup D (`ro`, `sro`, `ssro`) — `DR2_ERA5L_ACCUMULATION_202209_202402` bilinen birikimli değişken hatası için zorunlu 00:00 UTC onarım kapısı uygulanarak.
2. **Kar Depolama Eksikliği (Snow Drought):** ERA5-Land `sd` (SWE) ve `snowc` üzerinden Türkiye Doğu Anadolu / Toroslar kar havzaları analizi.
3. **Standardized Runoff Index (SRI) & Hidrolojik Kuraklık:** 115 HydroBASINS EU L6 araştırma alt havzasında SRI-1/3/6/12 (resmî 25 SYGM havzasından ayrı tutularak).
4. **Yeraltı Suyu / GRACE-FO Fizibilitesi:** NASA Earthdata kimlik doğrulama durumuna bağlı olarak GRACE/GRACE-FO TWS anomalisi fizibilite veya kontrollü pilot edinimi.
5. **Çoklu Kuraklık Yayılım Zinciri:** Meteorolojik (SPI/SPEI) -> Tarımsal/Toprak Nemi (SSMI) -> Bitki Örtüsü (VCI/VHI) -> Hidrolojik (SRI/SWE) gecikme ve bileşik kuraklık analizi.

## 2. Kapsam Dışı (Değişmez)

- Resmî DSİ/SYGM/MGM hidrolojik kuraklık ilanı, baraj işletme tahmini, ML model eğitimi ve frontend değişikliği.
