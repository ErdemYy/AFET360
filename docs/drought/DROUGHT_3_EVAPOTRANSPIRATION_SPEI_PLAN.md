# DROUGHT-3 — ET0/PET, İklimsel Su Dengesi ve SPEI Planı

**Statü:** Kontrollü yetkilendirme ile DROUGHT-3 uygulamasına hazır (`REVIEW_REQUIRED_WITH_LIMITATIONS`).

## 1. Önkoşullar (DROUGHT-2R V2'den)
- Aktif yağış referansı **`ERA5_LAND_MONTHLY_PRCP_1991_2020_V2`** (18 aylık ECMWF `DR2_ERA5L_ACCUMULATION_202209_202402` onarımı tamamlandı, `scipy==1.15.2` sayısal QA `PASS`). Önceki V1 (`SUPERSEDED_BY_DATA_REPAIR`) SPEI hesabına dahil edilmez.
- SPEI için iklimsel su dengesi `D = P − ET0` negatif değerler alabildiğinden Gamma yerine **3 parametreli Log-lojistik dağılım + tarafsız PWM** (Vicente-Serrano et al. 2010; Beguería et al. 2014) ayrı `method_version` ile uygulanır.

## 2. Veri İhtiyacı (ERA5-Land Aylık Grup B, 444 Ay)
- **Anlık/Durum Değişkenleri (`monthly_averaged_reanalysis`):** `2m_dewpoint_temperature`, `surface_pressure`, `10m_u_component_of_wind`, `10m_v_component_of_wind` (`2m_temperature` DROUGHT-1'de mevcut).
- **Birikimli Değişkenler (Known-Issue Guard Zorunlu):** `surface_solar_radiation_downwards`, `surface_net_solar_radiation`, `surface_net_thermal_radiation`, `total_evaporation`, `potential_evaporation` — `2022-09..2024-02` 18 ayı mutlaka `monthly_averaged_reanalysis_by_hour_of_day` (`time=00:00` UTC) ile edinilir.

## 3. Bilimsel Kapılar
1. **Known-Issue Guard:** Tüm Grup B birikimli değişkenleri `source_issues.py` (`RepairEvidenceRecord`) denetiminden geçer.
2. **ERA5-Land PEV ≠ FAO-56 ET0:** Sağlayıcı tanımlı `potential_evaporation` ile FAO-56 referans çim `ET0` ayrı değişken, yöntem ve baseline'dır.
3. **Günlük vs Aylık ET0 & Rüzgâr:** Aylık ortalama U/V bileşenlerinden skaler rüzgâr hızı türetilmez; aylık ortalama girdilerden üretilen yaklaşık ET0 (`APPROXIMATE_METHOD`), günlük Tmax/Tmin/radyasyon tabanlı standart günlük FAO-56 ET0 olarak sunulmaz.
4. **Alternatif PET:** Thornthwaite (1948) ayrı `EXPLORATORY` araştırma ürünü olarak etiketlenir; Hargreaves–Samani ulusal günlük Tmax/Tmin eksikliği nedeniyle `INSUFFICIENT_INPUTS` olarak raporlanır.
5. **Bütçe:** Yeni dış transfer üst sınırı **`250 MiB`** (`262.144.000 B`), smoke kapısı **`50 MiB`** (toplam 250 MiB içinde), tek aktif CDS isteği, CPU-only `<= 2` thread, Peak OS RSS `<= 2 GiB`, yeni disk `<= 3 GiB`.
