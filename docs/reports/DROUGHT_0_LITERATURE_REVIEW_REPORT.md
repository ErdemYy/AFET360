# AFET360 DROUGHT-0 — Kuraklık Bilimsel Literatür İnceleme Raporu

**Kapsam:** WMO, GWP, IPCC, UNCCD, FAO-56, EDO/GDO, NOAA, NASA, Copernicus CDS/CLMS, MGM, DSİ, Tarım ve Orman Bakanlığı ve Türkiye odaklı hakemli kuraklık yöntem aileleri.  
**Kaynak Dürüstlüğü:** Hiçbir kaynak veya DOI uydurulmamıştır; her yöntem için gerçek erişim seviyesi (`METADATA`) açıkça kayıt altındadır (`apps/api/afet360_api/drought/indicator_registry.py`).

## İncelenen 16 Yöntem Ailesi Özeti

1. **SPI (McKee et al. 1993; WMO-No. 1090):** 1/3/6/9/12/24 ay, Gamma + sıfır yağış olasılığı `q`, >=30 yıl donmuş baseline.
2. **SPEI (Vicente-Serrano et al. 2010, `10.1175/2009JCLI2909.1`):** `D = P - ET0/PET`, 3-parametreli Log-Logistic (negatif su dengesi destekli), PET yöntemine duyarlı.
3. **scPDSI / PDSI (Palmer 1965; Wells et al. 2004, `10.1175/1520-0442(2004)017<2335:ASPDSI>2.0.CO;2`):** İki katmanlı kova su dengesi, tek ölçekli, kar birikimini ihmal eder.
4. **SSMI (Hao & AghaKouchak 2013; Farahmand & AghaKouchak 2015, `10.1016/j.advwatres.2014.12.012`):** Non-parametrik Gringorten çizim olasılıkları; katman derinliği (`0–7` vs `0–100 cm`) zorunlu etiketlenir.
5. **SSI (Vicente-Serrano et al. 2012, `10.1061/(ASCE)HE.1943-5584.0000433`):** Akarsu debisi standartlaştırması; baraj regülasyonu durağanlığı bozar.
6. **SRI (Shukla & Wood 2008, `10.1029/2007GL032487`):** Toplam akış (yüzey + yeraltı drenajı); yönlendirilmemiş model çıktısıdır.
7. **VCI / TCI / VHI (Kogan 1995, 1997):** Uydu NDVI ve LST min-max konumlandırması; soğuk/enerji-kısıtlı Doğu Anadolu ilkbaharında VHI varsayımı bozulur.
8. **ESI (Anderson et al. 2011, `10.1175/2010JCLI3812.1`):** `AET/PET` oranının standartlaştırılmış anomalisi.
9. **VPD & FAO-56 Penman–Monteith ET0 (Allen et al. 1998, FAO-56):** Fiziksel enerji-aerodinamik referans çim buharlaşma talebi; Türkiye yarı-kurak bölgeleri için birincil standart.
10. **Hargreaves–Samani (1985) & Thornthwaite (1948):** Sıcaklık tabanlı ampirik PET yaklaşımları; yalnızca açık provenance etiketiyle karşılaştırma amaçlıdır (Thornthwaite ısınma yanlılığı taşır).
11. **Flash Drought Ailesi (Ford & Labosier 2017; Christian et al. 2019 SESR; Pendergrass et al. 2020 EDDI):** Tek evrensel tanım yoktur; çoklu tanım ailesi olarak izlenir.
12. **Türkiye Hidroklimatoloji Bağlamı:** Akdeniz kuru-yaz sıfır yağışı, İç Anadolu/Konya Kapalı Havzası yeraltı suyu çekimi, Doğu Anadolu/Toros kar depolaması (SWE) ve GAP/Çukurova sulanan vs yağışa bağlı tarım ayrımı temel tasarım kısıtlarıdır.
