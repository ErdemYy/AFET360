# DROUGHT-3 — ET0/PET, İklimsel Su Dengesi ve SPEI Planı (Öneri)

Statü: öneri; kullanıcı onayı olmadan başlatılmaz.

## Önkoşullar (DROUGHT-2'den)
- `ERA5_LAND_MONTHLY_PRCP_1991_2020_V1` yağış baseline'ı ve SPI altyapısı (Gamma fit, `q`, kuyruk muhasebesi) yeniden kullanılır.
- SPEI için `P − PET` negatif olabilir; Gamma uygun değildir. Log-lojistik (Vicente-Serrano ve diğ. 2010) veya kaynakla doğrulanmış alternatif dağılım gerekir; yöntem sürümü ayrı tutulur.

## Veri ihtiyacı (ERA5-Land aylık Grup B)
`2m_dewpoint_temperature`, `surface_pressure`, `10m_u/v_component_of_wind`, `surface_solar_radiation_downwards`, `surface_net_solar_radiation`, `surface_net_thermal_radiation`, `total_evaporation`, `potential_evaporation`. `2m_temperature` DROUGHT-1'de mevcut.

## Bilimsel kararlar
1. ET0 yöntemi: FAO-56 Penman–Monteith (tam girdiyle) birincil; Hargreaves–Samani ve Thornthwaite yalnız girdi eksikliğinde, ayrı `method_version` ile.
2. ERA5-Land `potential_evaporation` FAO-56 ET0 değildir; ayrı değişken olarak kalır.
3. Aylık ortalama girdilerden hesaplanan ET0, günlük hesabın aylık toplamı değildir; sınırlama olarak belgelenir. Mümkünse günlük ERA5 (MET-3) ile küçük karşılaştırma pilotu.
4. Rüzgâr: aylık ortalama U/V vektör büyüklüğü, ortalama skaler hız değildir.
5. Radyasyon: J/m², J/m²/gün, W/m², MJ/m²/gün birimleri ayrı tutulur; `total_evaporation` işaret kuralı doğrulanır.
6. SPEI için eşleşen P ve PET zaman kapsamı ayrıca denetlenir; baseline MET-3'ten ayrıdır.

## Bütçe önerisi
Grup B, 444 ay × ~9 değişken. DROUGHT-1 yağış/sıcaklık paketleri toplam yaklaşık 20,8 MiB olduğundan Grup B için tahmini ~90–110 MiB (garanti değil; metadata/ön boyut doğrulaması şart). Önerilen üst sınır 250 MiB, tek aktif CDS isteği, 50 MiB smoke kapısı. Ham veri Git dışında.

## Çıktılar
PET/ET0 hücre dizileri, iklimsel su dengesi, SPEI-1/3/6/9/12/24 adequacy ve yeniden hesap, SPI ile SPEI ayrışma analizi, il/havza özetleri, `dr_0004_*` additive migration ve salt okunur API.
