# AFET360 Deprem Modülü — Bilimsel Sınırlar ve Epistemolojik İlkeler

Bu belge, AFET360 Deprem Modülü (`EQ-0` – `EQ-9`) kapsamında yürütülen tüm araştırma, veri işleme, istatistiksel analiz, görselleştirme ve API çıktılarının uymak zorunda olduğu bağlayıcı bilimsel sınırları tanımlar. Bu sınırlar ana [Bilimsel Sınırlar](../SCIENTIFIC_BOUNDARIES.md) ve [Zaman Semantiği](../TEMPORAL_SEMANTICS.md) belgelerinin deprem alanına özgü genişletmesidir.

## 1. Deprem Modülünün Geçerli Bilimsel Kimliği

AFET360 Deprem Modülü bir **sismolojik araştırma, katalog analizi ve tehlike görselleştirme** platformudur. Aşağıdaki çıktılar bilimsel olarak geçerlidir:

| Çıktı Sınıfı | Geçerli Bilimsel İfade | Yasak İfade / Yorum |
| --- | --- | --- |
| **Gerçek zamanlı / tarihsel olay kataloğu** | Yetkili sağlayıcıların (USGS, AFAD, KOERI, EMSC, ISC) belirli revizyon ve belirsizlikle yayımladığı başlamış sismik olay kayıtları. | Kayıtların eksiksiz, tek-otoriteli veya kesin gerçek hiposantr olduğu iddiası. |
| **Gutenberg–Richter ($a$, $b$, $M_c$)** | Belirli zaman penceresi, coğrafi kapsam, magnitüd türü ve tamlık eşiği ($M_c$) için kestirilmiş istatistiksel frekans-büyüklük parametreleri ve güven aralıkları. | $b$-değeri düşüşünü tek başına yaklaşan büyük depremin kanıtı veya ön belirtisi olarak sunmak. |
| **Mekânsal-zamansal kümelendirme** | DBSCAN, HDBSCAN, ST-DBSCAN veya en yakın komşu (Zaliapin & Ben-Zion) yöntemleriyle tespit edilen istatistiksel yoğunluk kümeleri. | Kümenin tektonik nedensellik, aktif kırılma başlangıcı veya yaklaşan ana şok kanıtı olduğunu iddia etmek. |
| **Artçı deprem istatistikleri (Omori–Utsu, Båth, ETAS)** | Belirli ana şok sonrası gözlenen sönümlenme eğrisi veya koşullu, varsayımlara bağımlı olasılıksal artçı hız kestirimi. | Kesin artçı zamanı/konumu/büyüklüğü tahmini veya varsayımlardan bağımsız kesin olasılık sunumu. |
| **Olasılıksal sismik tehlike (PSHA / TDTH / ESHM20)** | Belirli geri dönüş periyodu ve yer hareketi modeli (GMM) varsayımları altında PGA, PGV veya spektral ivmenin aşılma olasılığı. | Tehlike (hazard) değerini bina hasarı, can kaybı veya doğrudan risk (risk) skoru olarak etiketlemek. |
| **Anomali / sismisite hızı değişimi** | Seçilen referans dönemine ve tamlık eşiğine göre istatistiksel sapma gözlemi. | Anomaliyi yaklaşan depremin kanıtı veya operasyonel uyarı gerekçesi olarak sunmak. |

## 2. Kesin Deprem Tahmini Yasağı

Geller vd. (1997, DOI: `10.1126/science.275.5306.1616`) ve Uluslararası Deprem Öngörüsü Komisyonu (ICEF — Jordan vd., 2011, DOI: `10.4401/ag-5350`) çerçevesine uygun olarak:

1. AFET360 **kesin (deterministik) deprem tahmini yapmaz**.
2. Sistem hiçbir zaman bir depremin kesin tarihini, saatini, enlem-boylamını, derinliğini veya büyüklüğünü önceden bildiğini iddia etmez.
3. Kara kutu derin öğrenme (LSTM, Transformer vb.) modelleriyle katalogdan deterministik deprem tahmini üretmek AFET360'ın hedefi değildir ve bilimsel olarak reddedilir.
4. Herhangi bir olasılıksal kestirim (ör. ETAS veya CSEP uyumlu araştırma deneyi), yalnızca açık hedef pencere, coğrafi alan, büyüklük aralığı, varsayım listesi, belirsizlik aralığı ve `RESEARCH_PREDICTION` / `official_warning=false` etiketiyle araştırma kapsamında değerlendirilebilir.

## 3. Deprem Erken Uyarısı (EEW) ile Deprem Öngörüsü Ayrımı

- **Deprem Erken Uyarısı (Earthquake Early Warning — EEW):** Deprem **başladıktan sonra** hızlı P-dalgalarının yoğun yerel sismometre ağlarıyla algılanması ve yıkıcı S-dalgaları ulaşmadan saniyeler önce uyarı üretilmesidir (Allen & Melgar, 2019, DOI: `10.1146/annurev-earth-053018-060457`; Kohler vd., 2020, DOI: `10.1785/0220190245`). Episantra yakın bölgede her zaman bir **kör bölge (blind zone)** bulunur.
- **AFET360 Sınırı:** AFET360 katalog Web API'leri üzerinden çalışır; gerçek zamanlı dalgaformu (waveform) işleme veya düşük gecikmeli sensör ağı işletmez. Dolayısıyla katalog API'si üzerinden **gerçek operasyonel deprem erken uyarı sistemi oluşturulduğu kesinlikle iddia edilmez**.

## 4. Sismik Tehlike (Hazard) ile Sismik Risk (Risk) Ayrımı

- **Sismik Tehlike (Seismic Hazard):** Fiziksel yer hareketinin belirli bir zaman penceresinde belirli bir eşiği aşma olasılığıdır (ör. 50 yılda %10 aşılma olasılığı / 475 yıl geri dönüş periyodu PGA).
- **Sismik Risk (Seismic Risk):** Tehlike × Maruziyet (nüfus, yapı stoku, kritik altyapı) × Kırılganlık (yapısal hasar fonksiyonları) bileşimidir.
- **Kural:** Doğrulanmış nüfus, yapı stoku, zemin ($V_{S30}$) ve kırılganlık verileri olmadan AFET360 doğrudan gerçek risk skoru veya bina güvenliği hükmü üretmez (`RiskAssessment` durumu `INSUFFICIENT_DATA` veya `NOT_AVAILABLE` kalır).

## 5. Katalog, Magnitüd, Derinlik ve Zaman Bütünlüğü Kuralları

1. **Magnitüd homojenleştirme yasağı:** $M_w$ (moment), $M_L$ (lokal/Richter), $m_b$ (cisim dalgası), $M_s$ (yüzey dalgası), $M_d$ (süre) ölçekleri fiziksel olarak farklıdır ve doygunluk davranışları değişir. Bilimsel kalibrasyon ve dönüşüm gerekçesi (ör. Kadirioğlu & Kartal, 2016; Scordilis, 2006) ile dönüşüm belirsizliği açıkça belgelenmeden farklı magnitüd türleri tek homojen seri olarak birleştirilmez; ham `magnitude` ve `magnitude_type` her zaman korunur.
2. **Eksik ve sabitlenmiş derinlik yasağı:** Eksik derinlik değeri hiçbir zaman `0` veya `0.0` ile doldurulmaz (`null` kalır). Sağlayıcıların standart sabit derinlik atamaları (ör. USGS `10.0 km` veya AFAD `7.0 km` sabit derinlik çözümü) gerçek yüksek duyarlıklı hiposantr derinliği olarak sunulmaz; mümkün olduğunda `depth_fixed` / `depth_type` veya sağlayıcı kalite notu ile işaretlenir.
3. **Katalog tamlığı ($M_c$) kuralı:** Gözlem ağları 1900'den günümüze dramatik biçimde yoğunlaşmıştır. Katalog tamlığı ($M_c(x, t)$) analiz edilmeden düşük magnitüdlü deprem sıklıkları farklı dönemler veya bölgeler arasında doğrudan karşılaştırılamaz (Wiemer & Wyss, 2000; Woessner & Wiemer, 2005; Mignan & Woessner, 2012).
4. **Zaman semantiği ve `as_of_eligible`:** `origin_time` (oluş zamanı), `updated_at` (sağlayıcı revizyon zamanı), `published_at` (ilk yayımlanma kanıtı) ve `retrieved_at` (AFET360 edinim zamanı) birbirinden ayrılır. Sağlayıcı geriye dönük ilk yayın zamanını kanıtlamadığı sürece `published_at=null` ve `as_of_eligible=false` korunur.
5. **Resmî uyarı ve araştırma çıktısı ayrımı:** `OfficialAlert` ile `ResearchAdvisory` / `ResearchPrediction` ayrı kanallardadır. AFET360 hiçbir koşulda AFAD, Kandilli Rasathanesi (KOERI) veya diğer yetkili kamu kurumlarının yerine geçmez.
6. **Gerçek veri ile sentetik/fixture veri ayrımı:** Test ve doğrulama fixture'ları `origin=SYNTHETIC` ve `synthetic=true` olarak etiketlenir; gerçek katalog kayıtlarıyla karıştırılmaz.
