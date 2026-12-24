# AFET360 — DROUGHT-5 Bilimsel Literatür İnceleme Raporu

- **Faz:** `DROUGHT-5`
- **İnceleme Tarihi:** `2026-12-24`
- **Kapsam Notu:** Aşağıdaki kaynaklar birincil ürün kullanıcı kılavuzları, DOI kayıtları ve resmî dokümantasyon üzerinden doğrulanmıştır; yalnızca özet/metadata erişimi olan akademik makaleler tam metin incelenmiş gibi sunulmamıştır.

## 1. İncelenen Birincil Kaynaklar ve Metodolojik Dayanaklar

| Kaynak / Ürün | Yazar / Kurum | DOI / Resmî URL | Lisans / Erişim | İnceleme Kapsamı | AFET360 DROUGHT-5 Uygulaması |
|---|---|---|---|---|---|
| **MOD13A1 Collection 6.1** (16-Day 500m VI) | Didan, K. (2021), NASA EOSDIS LP DAAC | `10.5067/MODIS/MOD13A1.061` — https://lpdaac.usgs.gov/products/mod13a1v061/ | NASA Open Data Policy | Ürün teknik şartnamesi (ölçek `0.0001`, fill `-3000`, geçerli aralık `[-2000, 10000]`, `pixel_reliability` kodları `0/1/2/3`) | Native 500m COG okuma, QA maskeleme, negatif geçerli NDVI korunması |
| **MOD11A2 Collection 6.1** (8-Day 1km LST) | Wan, Z., Hook, S., Hulley, G. (2021), NASA LP DAAC | `10.5067/MODIS/MOD11A2.061` — https://lpdaac.usgs.gov/products/mod11a2v061/ | NASA Open Data Policy | Ürün teknik şartnamesi (ölçek `0.02 K`, fill `0`, geçerli `[7500, 65535]`, 8-bit `QC_Day`/`QC_Night`) | Gündüz/Gece ayrı `degC` dönüşümü, `t2m`'den kesin ayrım |
| **VCI, TCI ve VHI Metodolojisi** | Kogan, F. N. (1995), *Advances in Space Research*, 15(11), 91–100 | `10.1016/0273-1177(95)00079-T` | Akademik (özet + birincil formül doğrulandı) | VCI/TCI min-max ölçekleme, VHI ağırlıklı birleşimi (`alpha=0.5`), enerji-kısıtlı bölgelerde TCI/VHI sınırlılığı | `vci_raw`/`vci_bounded`, `tci_day`/`tci_night`, `vhi` keşifsel `alpha=0.5` + soğuk/enerji-kısıtlı uyarı |
| **Evaporative Stress Index (ALEXI ESI)** | Anderson, M. C. et al. (2011, 2016), USDA ARS / NASA SERVIR | `10.1175/2010JHM1311.1` | NASA/USDA Open Scientific Data | Fiziksel tanım (termal IR ALEXI tabanlı `ET/PET` standartlaştırılmış anomali) | Standart ALEXI ESI `FEASIBILITY_ONLY`; yerel `ERA5_LAND_EVAPORATIVE_FRACTION_EXPLORATORY` ayrı isimlendirildi |
| **ESA WorldCover 10m 2021 v200** | Zanaga, D. et al. (2022), ESA WorldCover Consortium | `10.5281/zenodo.7254221` — https://esa-worldcover.org/ | `CC-BY-4.0` | Sınıf şeması (`10..100`), 10m çözünürlük, sulanan/kuru tarım ayrımının bulunmaması | 5 pilot bölge kesirsel arazi örtüsü, `irrigation_distinction_status=NOT_AVAILABLE_IN_ESA_WORLDCOVER` |
| **JRC European Drought Observatory (EDO)** | European Commission JRC | https://drought.emergency.copernicus.eu/ | Copernicus Open | Çoklu gösterge yaklaşımı (SPI + toprak nemi + fAPAR/bitki örtüsü anomalisi), tek göstergeden ilan yapılmaması | Çoklu gösterge çapraz doğrulama, resmî ilan yok |
| **CORINE Land Cover 2018** | Copernicus Land Monitoring Service (CLMS) | https://land.copernicus.eu/en/products/corine-land-cover | Copernicus Open | 100m sınıflandırma fizibilitesi | `FEASIBILITY_ONLY_NOT_ACQUIRED` olarak korundu |
| **Türkiye Tarımsal Kuraklık Araştırmaları** | MGM & Ulusal Hidroklimatoloji Literatürü | https://www.mgm.gov.tr/ | Resmî kamu yayını | İç Anadolu (Konya Ovası), Trakya, Çukurova ve GAP bölgelerinde kuraklık duyarlılığı | 5 agro-iklim pilot bölgesi seçimi (yarı kurak, Akdeniz, Marmara, GAP, nemli Karadeniz) |

## 2. Kritik Bilimsel Uyarılar

1. **VHI Enerji-Kısıtlı Bölgeler:** Karnieli et al. (2010) ve Kogan literatürü uyarınca yüksek rakımlı, kış/karlı veya nemli-bulutlu bölgelerde (ör. Doğu Karadeniz / Rize veya Ocak ayı İç Anadolu) düşük LST su bolluğu değil soğuk stresi anlamına gelebilir; bu bağlamda VHI kuraklık kanıtı olarak yorumlanamaz.
2. **LST vs Hava Sıcaklığı (`t2m`):** MODIS `LST_Day_1km` ve `LST_Night_1km` radyometrik yüzey (skin) sıcaklığıdır; ERA5-Land 2m hava sıcaklığına (`t2m`) fiziksel olarak eşdeğer değildir.
3. **Referans Dönemi Ayrımı:** Terra MODIS verisi Şubat 2000'de başladığından uydu referans dönemi `2001–2020` (`N <= 20`) olarak tanımlanmış ve `1991–2020` (`N = 30`) ERA5-Land iklim baseline'larından kesin olarak ayrılmıştır.
