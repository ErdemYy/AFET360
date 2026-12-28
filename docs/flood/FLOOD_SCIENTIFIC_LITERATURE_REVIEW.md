# AFET360 — Kapsamlı Bilimsel Literatür Taraması (Sel ve Taşkın)

**Sürüm:** 1.0 (Phase FL-0)  
**Tarih:** 12 Aralık 2026  
**Kaynak Tabanı:** [51 Doğrulanmış Bilimsel Kaynak](FLOOD_VERIFIED_REFERENCES.md)

---

## 1. Taşkın Duyarlılık Haritalama ve Mekânsal Makine Öğrenmesi

- **Yöntemler ve Bulgular:** Tehrany vd. (2015, `FL-REF-02`) ve Shafapour Tehrany vd. (2019, `FL-REF-03`), CBS tabanlı SVM ve kanıt inanç fonksiyonu (EBF) topluluklarının taşkın duyarlılığında yüksek ayırt edicilik sağladığını göstermiştir. Mosavi vd. (2018, `FL-REF-01`) taşkın öngörüsünde yapay sinir ağları, SVM, karar ağaçları ve topluluk (ensemble) yöntemlerini karşılaştırarak tek bir modelin tüm rejimlerde üstün olmadığını, hibrit ve fiziksel bilgi içeren tasarımların daha dayanıklı olduğunu vurgulamıştır.
- **Kritik Sınırlama — Mekânsal Veri Sızıntısı:** Roberts vd. (2017, `FL-REF-05`), Meyer vd. (2019, `FL-REF-06`) ve Ploton vd. (2020, `FL-REF-07`), mekânsal otokorelasyon içeren coğrafi verilerde rastgele bölünmenin (random train/test split) yapay olarak aşırı iyimser performans (ROC-AUC > 0,95) ürettiğini, ancak mekânsal blok veya havza-dışı (leave-basin-out) doğrulamada gerçek genelleme performansının ciddi ölçüde düştüğünü kanıtlamıştır.
- **AFET360 Çıkarımı:** Duyarlılık modelleri kesinlikle **rastgele piksel bölünmesiyle değerlendirilmeyecek**, havza-bazlı ve olay-bazlı mekânsal holdout zorunlu olacaktır. Ayrıca duyarlılık haritası asla kısa vadeli taşkın tahmini olarak sunulmayacaktır.

---

## 2. Hidrografi, Arazi ve Hidrolojik Bağlantılılık

- **HAND ve TWI:** Beven & Kirkby (1979, `FL-REF-13`) TOPMODEL çerçevesinde Topografik Islaklık İndeksini (TWI) tanımlamıştır. Nobre vd. (2011, `FL-REF-08`), mutlak yükseklik yerine en yakın drenaj kanalına göre bağıl yüksekliği ölçen **HAND (Height Above the Nearest Drainage)** modelini geliştirerek taşkın yatağı ayırt etmede fiziksel üstünlük sağlamıştır.
- **Küresel Hidrografi Ağları:** Lehner vd. (2008, `FL-REF-09`) HydroSHEDS'i, Lehner & Grill (2013, `FL-REF-10`) Pfafstetter tabanlı HydroBASINS ve HydroRIVERS ağlarını oluşturmuştur. Yamazaki vd. (2017, `FL-REF-12`; 2019, `FL-REF-11`) çoklu hata giderimi (bitki örtüsü, benek gürültüsü, şerit hatası) yapılmış **MERIT DEM** ve **MERIT Hydro** (~90 m) ürünleriyle akış yönü ve nehir genişliği doğruluğunu önemli ölçüde artırmıştır.
- **AFET360 Çıkarımı:** Ulusal drenaj topolojisi ve havza hiyerarşisi için HydroBASINS + MERIT Hydro omurgası, 30 m yerel arazi türevleri için Copernicus DEM GLO-30 birlikte kullanılacaktır.

---

## 3. Yağış–Akış Modelleme ve Hidrolojik Debi Öngörüsü

- **Kavramsal ve Fiziksel Modeller:** GR4J (Perrin vd., 2003, `FL-REF-14`) 4 parametreli yalın yapısıyla günlük akış simülasyonunda yüksek verimlilik sunar. HBV-light (Seibert & Vis, 2012, `FL-REF-15`) kar birikimi/erimesi bileşeniyle Doğu Anadolu ve Karadeniz yüksek rakımlı havzaları için önemlidir. SWAT+ (Bieger vd., 2017, `FL-REF-16`) arazi kullanımı ve toprak heterojenliğini temsil eder ancak kalibrasyon veri yükü yüksektir.
- **Makine Öğrenmesi ve Ölçümsüz Havzalar:** Kratzert vd. (2018, `FL-REF-17`; 2019, `FL-REF-18`), geniş örneklem havza veri setlerinde LSTM modellerinin bölgesel/ölçümsüz (ungauged) havzalarda kavramsal modelleri aşabildiğini göstermiştir. Nearing vd. (2024, `FL-REF-19`, *Nature*) küresel ölçekte ölçümsüz havzalarda aşırı taşkın öngörüsünde yapay zekâ destekli modellerin GloFAS referansına kıyasla belirgin iyileşme sağlayabildiğini ortaya koymuştur. Zaherpour vd. (2019, `FL-REF-04`) çoklu hidrolojik model topluluklarının ML ile ağırlıklandırılmasının tekil modellere üstün olduğunu göstermiştir.
- **Operasyonel Küresel/Bölgesel Sistemler:** EFAS (Thielen vd., 2009, `FL-REF-22`) ve GloFAS (Alfieri vd., 2013, `FL-REF-20`; Harrigan vd., 2020, `FL-REF-21`) topluluk (ensemble) meteorolojik öngörüleri dağıtık hidrolojik yönlendirme (LISFLOOD) ile birleştirerek olasılıksal debi öngörüsü üretir.
- **AFET360 Çıkarımı:** DSİ AGİ gözlem verisi kısıtlı olduğundan, ulusal ölçekte **GloFAS-ERA5 / GloFAS v4** tabanlı debi analizleri birincil açık kaynak referanstır; gözlem verisi temin edilebilen pilot havzalarda GR4J/HBV ve kalibre edilmiş ML/LSTM kıyaslanacaktır.

---

## 4. Hidrolik Taşkın Yayılımı ve DEM Sınırlamaları

- **2B Sığ Su Yaklaşımları:** Bates vd. (2010, `FL-REF-23`), LISFLOOD-FP'nin atalet (inertial) formülasyonuyla 2B taşkın simülasyonunu hızlandırmıştır. Sampson vd. (2015, `FL-REF-24`; 2016, `FL-REF-25`), açık erişimli küresel DEM'lerin (30–90 m) dikey gürültüsü, kanal batimetrisi eksikliği ve köprü/menfez temsil yetersizliği nedeniyle lokal su derinliği hatalarına yol açtığını göstermiştir.
- **AFET360 Çıkarımı:** Ulusal ölçekte yüksek çözünürlüklü 2B hidrolik simülasyon **hesaplama ve batimetri/DEM verisi bakımından uygulanabilir değildir**. Hidrolik modelleme (HEC-RAS 2D veya LISFLOOD-FP) yalnızca uygun veri bulunan seçili pilot kesitlerde, açıkça `SIMULATED` etiketiyle koşullu senaryo olarak ele alınır.

---

## 5. Uydu Tabanlı SAR Taşkın Tespiti ve Küresel Ürünler

- **SAR Yöntemleri:** Giustarini vd. (2013, `FL-REF-27`), Martinis vd. (2015, `FL-REF-29`) ve Twele vd. (2016, `FL-REF-28`) bulut örtüsünden bağımsız SAR geri saçılım değişim tespitiyle tam otomatik taşkın haritalama zincirleri geliştirmiştir.
- **Kentsel ve Topografik Sınırlamalar:** Pulvirenti vd. (2019, `FL-REF-31`) ve Zhao vd. (2022, `FL-REF-30`), kentsel alanlarda çift-yansıma (double-bounce) ve gölgeleme nedeniyle yalnızca SAR yoğunluğunun yetersiz kaldığını, interferometrik koherens bilgisinin kritik olduğunu göstermiştir.
- **Hazır Küresel Ürünler:** Pekel vd. (2016, `FL-REF-33`, JRC Global Surface Water) kalıcı su maskelemesi için temel referanstır. Tellman vd. (2021, `FL-REF-34`, *Nature* Global Flood Database) 2000–2018 arası 913 büyük olayı uyduyla haritalamıştır. Krullikowski vd. (2023, `FL-REF-32`) Copernicus Global Flood Monitoring (GFM) ürününün 3 algoritmalı topluluk olasılık yapısını belgelemiştir.
- **AFET360 Çıkarımı:** Sıfırdan terabaytlarca ham Sentinel-1 SLC işlemek yerine önce **Copernicus GFM, CEMS Rapid Mapping ve JRC GSW** ürünleri kullanılacak; eksik uydu geçişi hiçbir zaman "kuru/taşkın yok" (negative label) olarak yorumlanmayacaktır.

---

## 6. Meteoroloji, Aşırı Değerler, Bileşik Taşkın ve Doğrulama Metrikleri

- **Meteoroloji ve Toprak:** ERA5 (Hersbach vd., 2020, `FL-REF-35`), ERA5-Land (Muñoz-Sabater vd., 2021, `FL-REF-36`), CHIRPS (Funk vd., 2015, `FL-REF-37`), GPM IMERG (Huffman vd., 2020, `FL-REF-38`) ve SoilGrids 2.0 (Poggio vd., 2021, `FL-REF-39`) temel açık girdilerdir. Ancak reanaliz verileri konvektif aşırı yağış piklerini kaba ızgara nedeniyle yumuşatma eğilimindedir ve **operasyonel tarihsel tahmin** olarak etiketlenemez.
- **Ani Sel ve Bileşik Olaylar:** Georgakakos (2006, `FL-REF-46`) operasyonel Flash Flood Guidance (FFG) analitik çerçevesini tanımlamıştır. Zscheischler vd. (2018, `FL-REF-44`) ve Ward vd. (2018, `FL-REF-45`) kıyı su seviyesi ve nehir debisi arasındaki bağımlılığın delta ve kıyı taşkın tehlikesini artırdığını göstermiştir.
- **Aşırı Değer ve Metrikler:** Coles (2001, `FL-REF-43`) GEV ve GPD dönüş periyodu istatistiğinin temel başvuru kaynağıdır. Hidrolojik doğrulamada Nash–Sutcliffe (NSE; Nash & Sutcliffe, 1970, `FL-REF-40`) ve Kling–Gupta (KGE; Gupta vd., 2009, `FL-REF-41`), olasılıksal öngörüde ise kesinlikle uygun skorlama kuralları (CRPS, Brier Score; Gneiting & Raftery, 2007, `FL-REF-42`) standarttır.

---

## 7. Türkiye Taşkın Literatürü ve Yerel Bulgular

- **Ulusal Katalog Eksikliği ve Tutarsızlık:** Koç & Thieken (2018, `FL-REF-47`), Türkiye'deki farklı afet veri tabanları (AFAD/TABB, EM-DAT, uluslararası kayıtlar) arasında olay sayısı, konum hassasiyeti ve hasar raporlaması bakımından belirgin boşluklar olduğunu göstermiştir. Haltas vd. (2020, `FL-REF-48`), 1930–2020 arası Türkiye taşkın olaylarını standartlaştırmaya yönelik kapsamlı envanter çalışması sunmuştur.
- **11 Ağustos 2021 Batı Karadeniz / Bozkurt Afeti:** Halis vd. (2022, `FL-REF-49`) olayın sinoptik/orografik atmosferik dinamiklerini; Avcı & Ünsal (2023, `FL-REF-51`) Ezine Çayı havzasının dik morfometrik özelliklerinin ani sel şiddetini nasıl büyüttüğünü; Baycan & Boyraz (2025, `FL-REF-50`) ise Ezine Çayı'nın hidrodinamik modellemesini ve taşkın önlem senaryolarını incelemiştir.
- **AFET360 Çıkarımı:** Haber kaynakları tek başına mekânsal kesinlikli yer gerçeği (ground truth) kabul edilmez. Türkiye taşkın olay kataloğu çok kaynaklı çapraz doğrulama (SYGM/AFAD + CEMS + GFD + hakemli literatür + SAR) ve güven düzeyi puanlaması ile inşa edilmelidir.
