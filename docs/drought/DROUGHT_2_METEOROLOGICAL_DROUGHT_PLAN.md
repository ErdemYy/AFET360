# AFET360 DROUGHT-2 — Meteorolojik Kuraklık (SPI, Yağış Anomalileri & Baseline Freeze) Planı

**Statü:** Plan / Öneri (`NOT_STARTED`; kullanıcı açık onayı olmadan başlatılmaz)  
**Ön Koşul:** DROUGHT-1 kabulü + ERA5-Land aylık `1989–2025` Grup A (`tp`, `t2m`) tam doğrulaması.

## 1. DROUGHT-2 Kapsamı

1. **Kontrollü Bilimsel Baseline Freeze Önerisi (`1991–2020`, 360 ay + `1989–1990` 24 ay warm-up):**
   - Her `0,10°` Türkiye kara hücresi için 12 takvim ayına özgü tamlık, sıfır-yağış oranı `q`, yozlaşma (`all_zero`/`constant`) ve 1/3/6/9/12/24 aylık rolling pencere yeterliliği doğrulanır.
   - Yalnız tüm QC kapılarını geçen seri/ürün için kullanıcı onayıyla `ERA5_LAND_MONTHLY_1991_2020` baseline'ı ayrı ürün kimliğiyle dondurulabilir (MET-3 günlük ERA5 baseline'ı ayrı kalır).
2. **SPI-1 / 3 / 6 / 9 / 12 / 24 Motoru:**
   - Takvim ayına özgü Gamma + karma sıfır-yağış olasılığı `H(x) = q + (1-q)G(x)` ve non-parametrik Gringorten çapraz kontrolü.
   - Parametreler yalnız `1991–2020` fitting döneminde fit edilip `parameter_artifact_id` ile saklanır; `2021–2025` evaluation döneminde sızıntısız uygulanır.
3. **Yağış Anomalileri, Yüzdelikler ve CDD/Episode Entegrasyonu:**
   - Normalin yüzdesi, kümülatif yağış açığı, takvim-ayı yüzdelikleri, MET-5 CDD entegrasyonu, onset/duration/termination epizot tanımları.
4. **Bağımsız Yağış Çapraz Kontrolü (CHIRPS v2.0 / GPCC v2022):**
   - İstasyon paylaşımı nedeniyle tam bağımsızlık iddiası olmadan Türkiye seçili havzalarda (Konya, Gediz, Fırat–Dicle, Karadeniz) kontrollü aylık kıyaslama (`<= 150 MiB` ek bütçe önerisi).
5. **Bilimsel Sınırlar:** `official_drought_declaration=false`, `MODEL_NOT_TRAINED`, `forecast_active=false`.
