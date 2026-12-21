# DROUGHT-2 — SPI Bilimsel Protokolü (`wmo_spi_gamma_mle_mixed_q_v1.0`)

Kapsam: yalnız `ERA5_LAND_MONTHLY_PRCP_1991_2020_V1` ürününe özgü araştırma SPI'ı. Bu protokol resmî kuraklık ilanı, tahmin veya model doğrulaması değildir.

## 1. Girdi ve birim
- Kaynak: ERA5-Land aylık ortalama (`tp`, birim `m`, aylık ortalama günlük birikim). Aylık toplam: `tp × (ayın gün sayısı) × 1000` → `mm/ay` (artık yıl dahil).
- Paketlenmiş (CF `scale_factor`/`add_offset`) veri yok; `_FillValue = NaN`. Eksik ay `0` ile doldurulmaz.
- Dönemler: warm-up 1989–1990 (24 ay, yalnız kayan pencere bağlamı; SPI değeri üretilmez), referans 1991–2020 (360 ay, fitting), değerlendirme 2021–2025 (60 ay).

## 2. Kayan toplam
SPI-k penceresi için k ardışık ayın tamamı geçerli ve negatif olmayan olmalıdır; aksi halde sonuç `NaN`. SPI-24 için Ocak 1991 penceresi Şubat 1989'dan başlar (warm-up).

## 3. İstatistiksel model
Takvim ayına özgü (12 ayrı fit), hücre ve pencere başına:
- `q = P(x = 0)` = referans örneklemindeki sıfır oranı (epsilon yağışla ikame edilmez).
- Pozitif örnekler için 2 parametreli Gamma (`loc = 0`): Thom (1958) başlangıcı + Newton–Raphson MLE (`ln α − ψ(α) = ln x̄ − mean(ln x)`).
- Karma CDF: `H(x) = q + (1 − q)·G(x; α, β)`; `SPI = Φ⁻¹(H)`.
- Uygunluk: en az 24 geçerli referans örneği, en az 10 pozitif örnek, sıfır olmayan varyans, negatif yağış yok. Aksi halde `WITHHELD_INVALID_FIT` (alternatif sonuç sessizce konmaz).
- Kuyruk: `H`, `[1e-6, 1 − 1e-6]` aralığına kırpılır. Kırpılan örnek sayısı raporlanır; orijinal `H` saklanır. `[-3, 3]` gibi keyfî sınır yoktur. Kırpma sınırı `|SPI| = 4.7534`'tür; bu değere ulaşan SPI "sınır" anlamına gelir, büyüklük ölçüsü değildir.
- Dağılım uygunluğu: Gringorten (1963) çizim konumu `(sıra − 0,44)/(N + 0,12)`, eşitlikte deterministik ortalama sıra. Parametre aynı örnekten tahmin edildiği için standart KS p-değeri geçerli sayılmaz; yalnız maksimum sapma / RMSE tanılaması raporlanır.
- Sıfır yağış ve eksik veri ayrıdır; `NULL ≠ kuraklık yok` (`UNCLASSIFIED_INSUFFICIENT_DATA`).

## 4. Sızıntısız değerlendirme
Parametreler yalnız referans dönemi pencere bitişlerinden fit edilir. 2021–2025 yalnız dondurulmuş parametrelerle uygulanır (`OUT_OF_REFERENCE_APPLICATION`); 1991–2020 değerleri `IN_SAMPLE_CLIMATOLOGY`'dir. Bu ayrım ileri-bakış sızıntısı değil, normal tarihsel bilgi kullanımıdır; ancak örtüşen pencereler bağımsız gözlem sayılmaz. Bu sonuçlar tahmin doğrulaması veya ML test başarısı değildir.

## 5. Şiddet sınıfları (araştırma, McKee ve diğ. 1993 / WMO tarzı)
`≥ 2,0` aşırı ıslak; `[1,5; 2,0)` çok ıslak; `[1,0; 1,5)` orta ıslak; `(−1,0; 1,0)` normale yakın; `(−1,5; −1,0]` orta kurak; `(−2,0; −1,5]` çok kurak; `≤ −2,0` aşırı kurak. Sınırlar karşılıklı dışlayıcıdır. Bunlar resmî ulusal ilan, zarar kararı, yangın riski veya içme suyu kısıtı değildir.

## 6. Epizot (`mckee_1993_negative_run_reaching_neg1_v1`)
Ardışık negatif SPI dizisi, en az bir ayda `SPI ≤ −1` içeriyorsa araştırma göstergesi epizotu (`RESEARCH_INDICATOR_EPISODE`) olur. Eksik ay diziyi böler (devam varsayılmaz). Sol/sağ sansür, kesinti, toparlanma ve kuyruk-kırpılan ay sayısı kaydedilir. Hücre, il, havza ve ulusal epizotlar ayrı birimlerdir; hücre epizot sayısı bağımsız afet sayısı değildir.

## 7. Mekânsal özetler
- `CELL_SPI_AREA_WEIGHTED_SUMMARY`: hücre SPI'larının alan ağırlıklı özeti.
- `AGGREGATED_PRECIPITATION_SPI`: önce bölgesel aylık yağış serisi, sonra ayrı SPI fit'i. İkisi aynı bilimsel değişken değildir.
- İki payda: toplam hedef alan ve geçerli veri alanı.

## 8. Bilinen sınırlamalar
30 yıllık örneklem kuyruk (özellikle SPI ≤ −2) belirsizliğini büyütür; yüksek SPI-12/24 büyüklükleri kuyruk kırpmasına dayanabilir. Tek ürün (ERA5-Land) yeniden analizidir; bağımsız doğrulama bu fazda yapılmadı (CHIRPS/GPCC `NOT_ACQUIRED`).


## DROUGHT-2R Revizyonu (wmo_spi_gamma_mle_mixed_q_v2.0, 21 Aral�k 2026)
- Newton-Raphson yak�nsamas� art�k mutlak art�k (<=1e-8), ad�m boyutu (<=1e-10) ve max_iter ile denetlenir; incomplete gamma yak�nsamama/nonfinite durumlar�nda sessiz 0 yerine NaN d�ner.
- Alt ve �st kuyruk k�rpmas� ayr� raporlan�r; izole scipy==1.15.2 say�sal QA ge�ti (max_spi_abs_diff = 1,05e-10).
