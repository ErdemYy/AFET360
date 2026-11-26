# Risk kaydı

| ID | Olasılık / etki | Tetikleyici ve etkisi | Azaltım ve kapı | Sorumlu |
| --- | --- | --- | --- | --- |
| R01 | Yüksek / yüksek | FIRMS anahtarı veya arşiv yok | 2'de küçük Area isteği, 4'te standart arşiv kontrolü | Veri |
| R02 | Yüksek / yüksek | NWP as-of arşivi ve pozitif küme sayısı yetersiz | İleriye dönük topla, ufuk bazında INSUFFICIENT_DATA, 4 | Araştırma |
| R03 | Yüksek / yüksek | Bulut ve uydu geçişi yalancı negatif üretiyor | Kapsama maskesi, bağımsız kontrol ve sensitivity. 4 | Araştırma/CBS |
| R04 | Orta / yüksek | Zaman revizyonu veya aynı olay split sızdırıyor | Availability, purge, olay grupları ve kilitli test. 4/12 | Araştırma |
| R05 | Yüksek / yüksek | MGM/MTA/AFAD veya ticari provider kullanım izni eksik | Ayrı ürün rehberi ve yazılı izin, yayın kapısını tut. 7/8/10/14 | Ürün/veri |
| R06 | Orta / yüksek | Windows yeniden kurulumunda WSL 2 ve Docker ortamı yeniden doğrulama gerektirebilir | Phase 0B'de WSL 2, yerel daemon ve smoke geçti. Phase 1'de bağımlılık lock/migration doğrulaması | Altyapı |
| R07 | Orta / yüksek | Büyük raster/ansambl 15 GiB RAM'i ve diski sıkıştırır | Pilot 20 GiB disk, sınırlı tile, chunk ve tek worker. 3/5 | CBS |
| R08 | Orta / yüksek | GDAL/PROJ ABI veya CRS karışıklığı | Kilitli binary ortam, raster açma ve CRS fixture. 3 | CBS |
| R09 | Orta / yüksek | Eski veya resmî olmayan tahmin uyarı sanılır | Kanal, otorite, süre, bildirim reddi ve erişilebilir etiket. 10 | Ürün |
| R10 | Orta / yüksek | Secret/kişisel veri, tile/rapor çıkışında sızar | En az yetki, audit, scan, Graphify kapsamı. 13 | Güvenlik |
| R11 | Orta / yüksek | Tek pilot modelini ulusa genelleme | Bağımsız bölge ve sezon, haklar ve kaynak kapasitesi. 12 | Araştırma |
| R12 | Orta / orta | AFAD Python sertifika zinciri başarısız | TLS kontrolünü koru, onaylı CA/istemci ayarı ve Phase 7 smoke | Altyapı |
| R13 | Orta / orta | WebGL devre dışı veya tile kullanım limiti | Katman bütçesi, tablo alternatifi ve uygun tile kaynağı. 3/11 | Web |
| R14 | Orta / yüksek | Geçersiz yakıt, GMPE veya taşkın verisi | Model geçerlilik zarfı ve alan uzmanı kapısı. 5–8 | Araştırma |

Phase 0 teslimine engel kaydedilmedi. R01/R02 veri ve bilimsel yayın, R06 Phase 1 ortamı için ön koşuldu ve Phase 0B'de doğrulandı.

## Phase 0B açık kaynak kapıları

- **AFAD TLS (R12).** Windows curl ve Python farklı CA depoları kullanabilir. Kurumsal TLS ara sertifikası, özel kök veya eksik sunucu zinciri olası nedenlerdir. Kesin neden belirlenmedi. Phase 2'de genel sağlayıcı TLS tanı görevi açılır ve Phase 7 AFAD adaptöründen önce hedef ortamda tekrar edilir. Sunucunun sunduğu zincir, işletim sistemi ve Python güven deposu salt okunur karşılaştırılır. Kurumca onaylı CA bundle veya sistem güven deposunu kullanan istemci değerlendirilir. Sertifika ve hostname doğrulaması tüm seçeneklerde zorunludur.
- **FIRMS erişimi (R01).** [NASA MAP_KEY sayfasından](https://firms.modaps.eosdis.nasa.gov/api/map_key/) kullanıcı anahtar ister. Anahtar yalnız yerel sır deposuna veya işlem ortamına girilir. Phase 0 anahtarsız availability denemesi HTTP 401 döndü. Anahtarlı Area, ürün tarihçesi ve kota için Phase 2'de ayrı, küçük Muğla doğrulaması gerekir.
- **Etiket ve meteoroloji (R02–R04).** Sıcak nokta termal tespittir. Doğrulanmış yangın başlangıcı, tutuşma konumu ve yeni uydu tespit kümesi ayrı kavramlardır. Uydu geçiş aralığı, bulut, gözlem yokluğu, çoklu tespit ve diğer ısı kaynakları etiketleri etkiler. Aynı ihraç anında erişilebilir tarihsel meteoroloji koşuları ve uygun gözlem maskesi doğrulanana kadar operasyonel tahmin başarısı çıkarılmaz. Bilimsel kabul eşikleri aday kalır. [Araştırma planı](ML_RESEARCH_PLAN.md)

Phase 1A yerel çalışma doğrulaması üretim dağıtımı, sağlayıcı TLS uyumu veya bilimsel model başarısı sağlamaz. AFAD, FIRMS ve geçmiş meteoroloji veri kapıları ilgili fazlara açıktır.

## Phase 1A-R araştırma riskleri

- R02b. IFS tek nokta ve üç koşu tarihindeki bağlanabilirlik, sezon kapsamı veya geçmiş yayın kanıtı değil. 49R1 hindcast ile 50R1 operational koşu ayrımı. Archive kanıtı olmadan H5 forecast-time sonucu INSUFFICIENT_DATA.
- R03b. FIRMS sıcak nokta listesi negatif etiket için yetersiz. Swath coverage, cloud mask ve dedup olmadan gözlenmemiş hücre UNKNOWN/INSUFFICIENT_OBSERVATION. OGM olay erişimi ayrı izin konusu.
- R04b. 2024–2026 yalnız olası üç sezon. Ayrı eğitim, kalibrasyon ve iki tam tutulmuş sezon için ilave kanıt veya prospective kayıt gerekebilir. Aday eşikleri test skorundan sonra değiştirme.
- R15. Yanık havza ve label türü dışarı taşınabilirliği. H6 ancak yerel yağış/havza etiket desteğiyle, aksi halde sınırlı senaryo. [Araştırma planı](research/README.md)

## Phase 1B sonrasında açık girdiler

- R02b açık. Üç IFS arşiv örneğine erişilmişti. Sınanan Previous Runs tarihinde üç gecikme dilimi boştu. Geçmiş erişim ve yayın zamanları için bağımsız kanıt, sezon başına değişken/ufuk kapsaması ve IFS sürüm ayrımı daha sonra doğrulanacak.
- R03b açık. VIIRS gözlem maskesi, bulut ve gözlem fırsatı kaynağı doğrulanacak. Kapsama şeması ve negatif etiket bütünlüğü yazılım testleriyle ölçüldü. Gerçek etiket ve bilimsel geçerlik ayrıca ölçülecek.
- R04b açık. Tutulan sezon sayısı ve yeterli bağımsız olay sayısı doğrulanacak. Resmî/lisanslı Muğla sınırı ve grid orijini gerçek AOI ile seçilecek.
- FIRMS MAP_KEY ve AFAD TLS kapıları önceki statülerinde. H4 ve H6 veri yeterliliğine bağlı. Yeni kaynak sahibi, arşiv, lisans veya olay doğrulaması kaydedilmedi. [Temporal sözleşme](TEMPORAL_SEMANTICS.md) · [Araştırma dizini](research/README.md)


## Phase 1C operasyonel sınırlar

- DB veya işletim sistemi kesintisinden sonraki tekrar çalıştırma desteklenir. Dış yan etkilerin gelecekte idempotent yapılması gerekir.
- Kooperatif olmayan iş veya dış çağrı için durdurma ve izolasyon tasarımı açıktır. Bu faz yalnız asenkron sentetik handler’ı çalıştırır.
- Worker/attempt kayıtlarına otomatik retention uygulanmadı. Daha yüksek hacim öncesi bağlantı ve disk bütçesi ölçülmeli.
- Önceki Docker çıkış kodu 255’in kök nedeni açık. Favicon 404 düşük öncelikli teknik borç. Bilimsel riskler ilgili önceki kayıtlarında açıktır. [Worker ve scheduler](WORKER_AND_SCHEDULER.md)

## Phase 1D sonrasında açık kapılar

- İzole restore provası başarılı olsa bile üretim yedek rotasyonu, RPO/RTO ve felaket kurtarma süreleri ayrı doğrulanacak.
- GitHub Actions uzak yürütüm sonucu ve gerekiyorsa düzeltme, ilk push kaydında izlenir. [GitHub kurulum raporu](reports/GITHUB_INITIAL_SETUP_REPORT.md)
- FIRMS hotspot ile doğrulanmış başlangıç farkı, VIIRS kapsaması ve etiket gürültüsü, Muğla lisansı, tarihsel NWP ve yayın kanıtı, AFAD TLS, veri sızıntısı, gerçek model kalibrasyonu ve saha performansı açık. [Phase 2 hazırlığı](PHASE_2_READINESS.md)

## Phase 2A kaynak riskleri

AFAD’ın yeni servis endpoint’inde sertifika zinciri ve hostname doğrulaması açıkken sınırlı erişim probu HTTP 200 verdi. Eski TLS hatası bu ortamda yeniden üretilemedi ve kök nedeni kesinleşmedi. Lisans ve yeniden dağıtım açık. FIRMS MAP_KEY eksik. Erişim AUTH_REQUIRED ve Phase 2A’da FIRMS’e istek yapılmadı. Open-Meteo güncel tahmin erişimi, geçmiş yayın/erişim arşivi, kapsama veya bilimsel geçerleme sağlar diye yorumlanmaz. VIIRS maskesi, geçiş, bulut, etiket gürültüsü, Muğla hakları ve 5/10 km üretim grid’i açık. Veri sızıntısı, kalibrasyon ve gerçek afet başarısı sonraki deney kapısında değerlendirilecek. [Kaynaklar](DATA_SOURCES.md)

## Phase 2B açık riskleri

- Canlı Forecast yanıtında doğrulanmış koşu/yayın/erişim zamanları ve model kimliği eksik. Arşiv araştırmasında kaynak kanıtı ve as-of kapısı açık tutulur.
- Üç deneme noktasının temsil gücü sınırlı. Sağlayıcının kara hücresi ve planlanan native grid değişimi konum ve kaynak çözünürlüğü incelemesi gerektirir.
- İkincil değişkenlerin gerçek Muğla kapsamı, meteorolojik doğruluk, kalibrasyon ve 24/48/72 saat performans karşılaştırması açık. Canlı kapsama yalnız kayıt bütünlüğünü ölçer.
- Sağlayıcı kota, erişim ve şema değişikliği kontrollü işletimi etkileyebilir. Geçici hatalarda kuyruk ve tazelik metadata'sı izlenir. Ticari kullanım için ayrı erişim gereklidir. [Entegrasyon](OPEN_METEO_INTEGRATION.md)

## Phase 2C açık riskleri

- **Gözlem kapsamı (ObservationCoverage) bilinmiyor:** FIRMS Area API yalnız tespit edilen sıcak noktaları döner; bulut, uydu geçiş geometrisi ve sensör kapsaması maskesi henüz ayrı uydu ürününden elde edilmedi. Boş yanıt negatif etiket kanıtı değildir.
- **Suomi-NPP NRT teslimi sona erdi.** 24 Kasım 2026 Data Availability sorgusunda `max_date=2026-11-02` görüldü. NASA son teslim tarihini 2 Kasım olarak açıkladı. Sonraki güncel pilot için NOAA-20 ve NOAA-21 adaydır. [NASA FIRMS duyurusu](https://firms.modaps.eosdis.nasa.gov/content/notifications/firms/news.html)
- **Yayın / erişilebilirlik kanıtı eksik:** Area API yanıtı `published_at`/`available_at` sağlamadığından `as_of_eligible=false` korunur.
- **Muğla pilot bbox sınırı:** `27.2,36.3,29.7,37.6` istek kutusu resmî il sınırı veya 5/10 km üretim grid'i yerine geçmez. [NASA FIRMS entegrasyonu](NASA_FIRMS_INTEGRATION.md)

## Phase 2D–2F açık noktaları

- AFAD TLS probu geçti. Önceki TLS arızasının kök nedeni ile gerçek katalog saklama ve dağıtım hakkı açık.
- Muğla OSM/TR-48 sürüm 78 akademik referans olarak kabul edildi. Araştırma AOI türetimi, dış dağıtım ve tile kullanım koşulları açık. [Pilot referansı](MUGLA_PILOT_BOUNDARY.md)
- 30 Kasım 2026 ICON native grid geçişi sonrası gerçek çözünürlük, örnek noktası, birim ve değişken gerilemesi kontrol edilmeli.
- Gerçek yayımlanma ve gözlem fırsatı kanıtı bulunmayan örnekler eğitim ve katı as-of için uygun değildir. [Bilimsel matris](SCIENTIFIC_DATA_READINESS.md)

## Phase 3A açık riskleri

| Risk | Durum ve sınır |
| --- | --- |
| Basemap, tile, stil ve terrain hakları | Phase 3B öncesi ayrı onay. [Tile ön inceleme](PHASE_3_READINESS.md) |
| Kıyı, ada, su ve kara maskesi | Açık. Nominatim sadeleştirmesi ile akademik referans kullanılır. |
| Örnekleme ve kaynak kapsaması | Üç hava noktası, iki tarihsel edinim. FIRMS swath ve bulut bilinmiyor, as-of false. |
| Ulusal ölçek ve yüksek eşzamanlı yük | Pilot benchmark ölçüldü. Ulusal CRS ve kapasite ayrı araştırma gerektirir. |
| Veri hakları ve bilimsel geçerleme | AFAD saklama/paylaşım hakkı, meteoroloji yayın zamanı ve model doğrulaması açık. |

## Phase 3B inceleme riskleri

- Vektör altlık üçüncü taraf hizmet erişimine bağlı. Nötr harita, açık atıf ve tekrar deneme sağlanır. Uydu görüntüsü için edinim tarihi, çözünürlük, kapsama, kaynak hakları ve taşıma maliyeti ayrı değerlendirilir. [Altlık koşulları](MAP_BASEMAP_LICENSES.md)
- Tarihsel meteoroloji manifest ve konum sunumu ile sınırlı. Saatlik uydu veya meteoroloji kapsamı, doğrulanmış yayın zamanı ve bilimsel as-of hazırlığı ayrı araştırma kapılarıdır. [Katman anlamları](MAP_LAYER_CONTRACTS.md)
- Görsel kullanıcı kabulü, cihaz erişilebilirliği ve operasyonel yayına uygunluk bağımsızdır. [Görsel QA](reports/PHASE_3B_VISUAL_QA.md)

## Phase 3B kapanışı sonrası açık sınırlamalar ve Phase 3C hazırlık riskleri

- **Erişilebilirlik ve donanım (Phase 11):** Fiziksel mobil cihaz testi ve tam WCAG denetimi henüz yapılmadı; mevcut Phase 3B/3B-R kabulü masaüstü/emüle responsive doğrulamayı ve kullanıcı görsel onayını kapsar.
- **Altlık ve uydu görüntüsü (R13):** OpenFreeMap vektör altlığı ve nötr fallback aktiftir; gerçek uydu görüntüsü altlığı mevcut değildir ve sahte uydu altlığı eklenmez.
- **DEM, raster ve topografya (Phase 3C, R07/R08):** DEM edinimi, dikey datum (`EGM2008` / `WGS84`), NoData/kıyı maskesi, GDAL/PROJ ABI uyumu, 20 GiB disk ve 15 GiB RAM sınırları ile sağlayıcı lisans/erişim koşulları (Copernicus DEM GLO-30 ve alternatifleri) Phase 3C başlangıcında ayrıca doğrulanacaktır. [Phase 3C hazırlığı](PHASE_3_READINESS.md#phase-3c-başlangıç-hazırlığı-dem-raster-ve-topografya)
- **Bilimsel veri ve model kapıları (Phase 4/7/12, R02–R05):** Tarihsel meteorolojik saatlik grafik erişimi, VIIRS gözlem kapsamı, bulut maskesi ve swath verisi, gerçek negatif eğitim etiketleri, tarihsel yayın zamanı (`published_at`) kanıtı, bağımsız bilimsel doğrulama, model eğitim yeterliliği ve AFAD kalıcı saklama/yeniden dağıtım lisansı açık kalır. [Phase 3B nihai kabulü](reports/PHASE_3B_FINAL_ACCEPTANCE.md)

## Phase 3C Backend sonrası açık topografya ve bilimsel riskler

- **DSM / DTM ve dikey doğruluk:** Copernicus DEM GLO-30 bir DSM'dir (bitki örtüsü/yapı içerir) ve 2011–2015 TanDEM-X edinimlerine dayanır; çıplak arazi DTM'si değildir, sonraki arazi değişikliklerini yansıtmaz ve bağımsız geodezik yer ölçümüyle doğrulanmamıştır.
- **Dikey datum ve kıyı/deniz maskesi:** `EGM2008` ortometrik yüksekliği (`EPSG:3855`) WGS84 elipsoitine dönüştürülmemiştir; doğrulanmış kara/deniz maskesi ve yüksek çözünürlüklü kıyı geometrisi yoktur.
- **Yeniden dağıtım ve görsel tile kodlaması:** Ham DEM ve COG dosyaları yerel `.local/terrain/` altında kalır; kamu yeniden dağıtımı Copernicus lisans ve atıf koşullarına tabidir. MapLibre 3D terrain tile kodlaması (`Terrain-RGB` / `Terrarium`) Phase 3C Frontend (Codex) aşamasına bırakılmıştır.
- **Süren dış kapılar:** Open-Meteo 30 Kasım 2026 grid değişikliği takibi, gerçek uydu basemap, VIIRS gözlem kapsamı, `as_of_eligible=false`, negatif eğitim etiketi, model eğitim hazırlığı, AFAD lisansı, fiziksel mobil test ve tam WCAG denetimi açık kalır. [Phase 3C Backend raporu](reports/PHASE_3C_BACKEND_REPORT.md)

## Phase 3 nihai kapanışı sonrası açık teknik ve bilimsel sınırlamalar

Phase 3 coğrafi altyapı kabulü (`ACCEPTED / CLOSED`), afet tahmin modellerinin bilimsel olarak doğrulandığı anlamına gelmez. Aşağıdaki 18 sınırlama çözülmüş kabul edilmez ve Phase 4+ / 7 / 11 / 12 kapılarında izlenir:
- **Arayüz, erişilebilirlik ve altlık:** Fiziksel mobil cihaz testi, tam WCAG denetimi ve gerçek uydu basemap eksikliği.
- **Topografya ve DEM sınırları:** DSM ile çıplak arazi DTM farkı, Copernicus DEM edinim yaşı (2011–2015), gerçek dünya düşey doğruluğu (bağımsız geodezik kontrol yok), `EGM2008` dikey datum farkı, doğrulanmış kara/deniz maskesi eksikliği ve raster yeniden dağıtım koşulları.
- **Bilimsel doğrulama ve Phase 4 veri kapıları:** Bağımsız bilimsel doğrulama, VIIRS swath ve bulut maskesi eksikliği, `UNKNOWN` observation coverage, tarihsel yayın kanıtı (`published_at`) eksikliği, `as_of_eligible=false` zamansal uygunluk, negatif eğitim etiketi eksikliği (`0`), model eğitim hazırlığı eksikliği, AFAD lisans/saklama kısıtlamaları ve Open-Meteo 30 Kasım 2026 grid değişikliği takip maddesi. [Phase 3 nihai kabulü](reports/PHASE_3_FINAL_ACCEPTANCE.md) · [Phase 4A hazırlığı](PHASE_4A_READINESS.md)

## Phase 4A ampirik bulguları ve açık bilimsel riskler (26 Kasım 2026)

- **Phase 4A-R3 güncellemeleri:** (a) VNP13A1 Mayıs ayı `snow_ice` yüksekliği MODIS/VIIRS QA rank-key hatasından kaynaklanıyordu (`rank 2 = Acceptable`, gerçek `snow_ice = 0`) ve düzeltildi; (b) CDS v2 `reanalysis-era5-land` tek istekte 9 değişken için `403 cost limits exceeded` döndürdüğünden 5 değişken grubuyla aylık bütünlük korunarak çözüldü (`2020-02` doğrulandı, 95 ay kuyrukta); (c) NOAA GFS 4 lead × 5 değişken ile tüm 2021–2025 (`1.826` gün) `24,50 GiB` tutarak 20 GiB sınırını aşar — Mayıs–Ekim (`12,35 GiB`) + kontrol blokları (`~0,94 GiB`) bütçe içi alternatif olarak sunuldu ve `strict_as_of_eligible = 0` korundu; (d) 2021–2025 Mayıs–Ekim VIIRS kesin `7.613` AOI çifti (`1,268 TiB`) açık kullanıcı yetkisi bekler. [Phase 4A-R3 raporu](reports/PHASE_4A_R3_REPORT.md)

- **NASA Earthdata Login kapısı (`BLOCKED_USER_ACTION`):** LP DAAC (`VNP14IMG`/`VJ114IMG`) ve LAADS DAAC (`CLDMSK_L2_VIIRS_*`) piksel indirmeleri `HTTP 302 -> urs.earthdata.nasa.gov` yetkilendirmesi ister. Ücretsiz Earthdata Login token'ı yerel `.env`'ye eklenmeden piksel düzeyi bulut/yangın maskesi indirilemez ve `OBSERVED_NEGATIVE` eğitim etiketi üretilemez (`ObservationCoverage = UNKNOWN` korunur).
- **Open-Meteo `era5_land` eksik değişkenleri ve saatlik ağırlıklı kota:** Canlı doğrulamada Open-Meteo `era5_land` uç noktasının Muğla için yağış, rüzgâr, basınç ve kısa dalga radyasyonunda `0/48` dolu döndüğü; `era5` (0,25°) uç noktasının 11 değişkende `%100` dolu olduğu kanıtlandı. Ücretsiz saatlik ağırlıklı kota (5.000 çağrı/saat) 19/40 batch'te dolduğu için 2022–2025 `PENDING_QUOTA_WINDOW` olarak checkpoint'te tutulur; doğrudan 0,1° ERA5-Land NetCDF için ücretsiz Copernicus CDS hesabı (`BLOCKED_USER_ACTION`) gerekir.
- **Tarihsel NWP yayın kanıtı (`as_of_eligible = false`):** Open-Meteo Historical Forecast (2021–2025) ve Previous Runs (2024–2025, 24/48/72s) erişilebilir olmakla birlikte bağımsız `published_at` kanıtı sunmadığından katı `as-of` (H5) için uygun değildir.
- **30 Kasım 2026 Open-Meteo DWD ICON native grid geçişi:** Henüz gerçekleşmemiştir (`UPCOMING_NOT_YET_OCCURRED`); geçiş sonrasında koordinat ve grid sürüm tutarlılığı yeniden doğrulanacaktır. [Phase 4A raporu](reports/PHASE_4A_REPORT.md)


## Phase 4A-R2 açık bilimsel ve operasyonel riskleri

- **VIIRS çok yıllı ağ transferi (R03c):** NASA Harmony 7/7 VIIRS ürününde uzamsal altkümeleme (`spatial_subsetting=false`) desteklemediğinden streaming + geçici silme yerel diski `< 500 MiB` tutsa da ham ağ transferi 2021–2025 yangın sezonu için `~1,23 TiB`, 2021–2025 tam yıl için `~2,46 TiB`, 2018–2025 tam yıl için `~3,65 TiB` düzeyindedir. Çok yıllı çalıştırma kullanıcı onaylı A/B/C seçeneğine bağlıdır.
- **NOAA GFS S3 `Last-Modified` ve efektif lead sınırı (R02c):** AWS Open Data S3 `Last-Modified` başlığı aynı gün `~03:47–03:59 UTC` görünse de nesne değişimi/backfill'i kriptografik olarak dışlamaz (`strict_as_of_eligible_count = 0`). Ayrıca `00Z f024` tahmininin erişim anında kalan efektif lead süresi `20,21` saattir; `06:00 UTC` yayımı için `f030/f054/f078` hizalaması gerekir.
- **Open-Meteo vs CDS `t2m` farkı (R02d):** `2020-07-15` Muğla noktasında ölçülen `1,9264 °C` farkın DEM lapse-rate/orografi kaynaklı olduğu hipotezi bağımsız yükseklik-orografi analizi yapılana kadar kesinleşmemiştir; iki kaynak birbirine karıştırılmaz.
- **2021 sınıf dengesizliği (R04c):** Muğla AOI v1'deki `10.412` VIIRS termal tespitinin `7.374`'ü (`%70,8`) 2021 yılındadır; Phase 4B'de zamansal bloklama ve olay bazlı gruplama zorunludur.
