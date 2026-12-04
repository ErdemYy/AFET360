# AFET360 Deprem Modülü — Bilimsel Araştırma Protokolü

Bu belge, AFET360 Deprem Modülü (`EQ-0` – `EQ-9`) için araştırma bölgesi seçeneklerini, tarihsel katalog dönemlerini, bilimsel analiz yöntemlerini, ileri araştırma fizibilitesini ve test edilebilir aday araştırma hipotezlerini tanımlar. Mevcut orman yangını bitirme projesi kapsamı (`Phase 4A` Muğla AOI v1 ve H1–H6) değiştirilmez.

---

## 1. Araştırma Bölgesi Seçenekleri (Coğrafi Kapsam Karşılaştırması)

Mevcut kabul edilmiş Muğla Araştırma AOI v1 (`OSM TR-48 relation 223136 v78`, `EPSG:32635`, 10 km / 5 km grid) **orman yangını modülü için korunur ve değiştirilmez**. Deprem araştırmalarında idari il sınırları aktif tektonik sistemleri (ör. Gökova Fayı, Yatağan–Milas fay zonu, Fethiye–Burdur Fay Zonu, Helen Yayı / Rodos–Kerpe açıkları) keyfi biçimde keser. Özellikle 20 Temmuz 2017 Bodrum–Kos ($M_w$ 6.6) depremi gibi Muğla'yı doğrudan etkileyen açık deniz (offshore) kaynakları idari il sınırının dışında kalmaktadır.

Bu nedenle deprem modülü için ayrı, sürümlenmiş bir **Earthquake Research AOI** önerilmekte olup üç aday kapsam karşılaştırılmıştır (kesin sınır kullanıcı onayı olmadan sabitlenmez):

| Değerlendirme Kriteri | Seçenek A: Muğla + Yakın Açık Deniz Tamponu (`EQ-AOI-A`) | Seçenek B: Ege Bölgesi ve Doğu Ege Denizi (`EQ-AOI-B`) *(Önerilen Birincil Kapsam)* | Seçenek C: Türkiye ve Yakın Çevresi Tektonik Bölgesi (`EQ-AOI-C`) |
| --- | --- | --- | --- |
| **Aday BBox (WGS84)** | `26.5°E – 30.2°E`, `35.8°N – 38.0°N` (Muğla + Gökova + Kos + Rodos kuzeyi + Fethiye körfezi) | `25.0°E – 31.5°E`, `35.0°N – 40.5°N` (Batı Anadolu Graben Sistemi + Doğu Ege + Helen Yayı doğu kesimi) | `25.0°E – 45.5°E`, `35.0°N – 43.0°N` (KAFZ, DAFZ, Batı Anadolu, Kıbrıs & Helen Yayları) |
| **Bilimsel Temsil Gücü** | Yerel Muğla sismisitesi için yüksek; ancak bölgesel gerilme rejimi ve komşu graben etkileşimleri kesilir. | **Yüksek:** Batı Anadolu K–G açılma rejimi, Gökova–Büyük Menderes–Gediz–Simav grabenleri, Fethiye–Burdur Fayı ve Muğla offshore kaynaklarını bütünlüklü kapsar. | **Çok Yüksek:** Ulusal ölçekte tüm ana tektonik rejimleri (doğrultu atımlı, normal, dalma-batma) kapsar; ancak tek CRS ve homojen $M_c$ varsayımı zorlaşır. |
| **Tarihsel Katalog Yeterliliği** | $M \ge 4.0$ için orta; $M \ge 5.5$ için örneklem dar (Gutenberg–Richter ve ETAS parametre varyansı yüksek). | **Yeterli:** 1970–günümüz ve 2000–günümüz dönemlerinde $M_c$, $b$-değeri, kümelendirme ve artçı analizleri için istatistiksel olarak güçlü örneklem. | **Çok Geniş:** Yüksek istatistiksel güç; ancak bölgesel ağ yoğunluğu heterojenliği nedeniyle mekânsal $M_c(x,t)$ modellemesi zorunlu. |
| **Fay Sistemi Kapsamı** | Gökova, Milas, Yatağan, Muğla, Fethiye–Burdur güney ucu. | Tüm Batı Anadolu + Doğu Ege açık deniz fayları (2017 Bodrum–Kos, 2020 Sisam–İzmir, 1957 Fethiye dahil). | Tüm MTA Diri Fay Haritası ve GEM Doğu Akdeniz fayları. |
| **Tahmini Veri Hacmi / Olay Sayısı (2000–günümüz, $M \ge 2.5$)** | Düşük (~5.000–15.000 olay, < 15 MB JSON). | **Orta (~30.000–90.000 olay, ~30–100 MB JSON)** — yerel PostgreSQL/PostGIS ve 15 GiB RAM ile rahat işlenir. | Yüksek (~150.000–400.000+ olay, çoklu sağlayıcı uzlaştırmasında indeks ve bellek yönetimi gerektirir). |
| **Hesaplama Maliyeti** | Düşük (saniyeler). | **Dengeli (saniyeler–dakikalar, CPU dostu).** | Orta-yüksek (uzlaştırma, ST-DBSCAN ve ETAS kalibrasyonunda daha yüksek CPU/RAM). |
| **Modelleme Uygulanabilirliği** | Sınırlı (az büyük olay nedeniyle ETAS/PSHA doğrulaması zayıf). | **Yüksek (en iyi bilim/kaynak dengesi).** | Yüksek, ancak fazlandırma (önce B, sonra C ölçekleme) önerilir. |

> **Onaylı Kapsam (27 Kasım 2026 — Kullanıcı Kararı):** Birincil araştırma alanı **`eq-aoi-aegean-v1`** (`25.0–31.5°E, 35.0–40.5°N`) ve iç içe odak alt-bölgesi **`eq-aoi-mugla-offshore-v1`** (`26.5–30.2°E, 35.8–38.0°N`) olarak onaylanmıştır. Bu sınırlar yalnızca araştırma alanıdır (resmî idari veya tektonik sınır değildir); mevcut Wildfire Muğla AOI v1 değiştirilmez. Tüm Ege için tek UTM zonu (`EPSG:32635`) varsayılmaz; `EQ-1` içinde `EPSG:4326` + WGS84 elipsoidal jeodezik uzaklık (`pyproj.Geod`) uygulanmıştır.

> **Onaylı Tarihsel Kapsam (27 Kasım 2026):** Birincil analiz `2000–günümüz`, yüksek çözünürlüklü alt pencere `2010–günümüz`, büyük deprem bağlamı `1970–günümüz` ($M \ge 5.0$), `1900+` ISC-GEM sonraki fizibiliteye bağlıdır; "günümüz" her edinimde `cutoff_at` UTC zaman damgasıyla sürümlenir.

> **Onaylı Aday Hipotezler:** `EQ-H1`, `EQ-H2`, `EQ-H3` ve `EQ-H5` birincil adaylardır; `EQ-H4` veri yeterliliğine bağlı koşullu hipotezdir. Ana wildfire tez hipotezleri (`H1–H6`) değiştirilmez. EQ-2'de 4 referans penceresinde (`230/230` tam payda muhasebesi, end-to-end recall `%93,02`) `0/200` çift düzeyi (`%95` Wilson üst sınır `%1,88`) ve `0/119` olay düzeyi (`%95` Wilson üst sınır `%3,13`) yanlış birleştirme, ayrıca `371` çapraz-sağlayıcı gerçek hard-negative çiftte `0` yanlış birleştirme gözlenmiş; ancak üst sınırlar `%1` üzerinde ve referans protokolü yarı-bağımsız olduğundan `EQ-H1` henüz **`NOT_YET_PROVEN`** durumundadır.

> **EQ-4 Katalog Tamlığı ve Magnitüd Homojenliği Uyarısı (EQ-2 Kapanış Notu):** `eq2-aegean-v1` snapshot'ı `2000–cutoff` için $M \ge 3.5$, `1970–1999` için $M \ge 5.0$ eşiğiyle edinilmiş olup `27` farklı homojenleştirilmemiş magnitüd ölçeği içerir. Bu nedenle `EQ-4`'te $M_c$ ve Gutenberg–Richter kestirimleri bu snapshot üzerinde yalnızca bölgesel $M \ge 3.5$ eşiğiyle sınırlıdır; $M < 3.5$ düşük magnitüd analizleri gelecek fazda yalnızca odak alt-bölgesi (`eq-aoi-mugla-offshore-v1`) veya `2010+` alt penceresi için ayrı, bütçelenmiş bir edinim olarak değerlendirilecektir (`eq2-aegean-v1` değiştirilmez).

---

## 2. Tarihsel Katalog Dönemleri Değerlendirmesi

Sismik ağların istasyon yoğunluğu, dijitalleşme düzeyi ve lokasyon algoritmaları zaman içinde önemli ölçüde değişmiştir. Tüm tarihsel kataloğun homojen ve eksiksiz olduğu varsayılamaz.

| Aday Dönem | Gözlem Ağı ve Veri Karakteri | Beklenen Katalog Tamlığı ($M_c$ Eğilimi) | Sağlayıcı Erişimi | Bilimsel Uygulanabilirlik |
| --- | --- | --- | --- | --- |
| **1900–günümüz** | Erken aletsel dönem (1900–1963); düşük istasyon sayısı, yüksek episantr/derinlik belirsizliği, ağırlıklı $M_s$/$m_b$ ve makrosismik derlemeler. | Çok değişken ($M_c \approx 5.0–6.0+$ erken dönemde). | ISC-GEM, USGS (kısmi), KOERI/AFAD tarihsel derlemeler. | Yalnızca **büyük deprem ($M \ge 5.5–6.0$) uzun dönem tektonik envanteri** ve PSHA büyük olay doğrulaması için; düşük magnitüd sıklık kıyası **geçersiz**. |
| **1970–günümüz** | WWSSN ve ISC Bülteni modernizasyonu; bölgesel istasyon artışı; ISC Rebuild (1964–2010) kapsar. | Orta-değişken ($M_c \approx 4.0–4.5$ 1970–1990 arası). | USGS, ISC, EMSC (kısmi), AFAD/KOERI. | Orta-büyük depremler ($M \ge 4.0$) için uzun dönem arka plan sismisitesi ve büyük sekans karşılaştırması. |
| **1990–günümüz** | Türkiye'de sayısal genişbant istasyonların artışı; EMSC ve USGS ComCat modernizasyonu. | İyileşen ($M_c \approx 3.0–3.8$). | USGS, EMSC, ISC, AFAD, KOERI. | Bölgesel $b$-değeri ve büyük sekans (1999, 2011, 2017, 2020, 2023) karşılaştırması. |
| **2000–günümüz** *(Önerilen Birincil Analiz Dönemi)* | AFAD Ulusal Deprem Gözlem Ağı ve KOERI genişbant genişlemesi; yüksek çözünürlüklü revizyonlar ve $M_w$/$M_L$ raporlaması. | **Yüksek ve ölçülebilir** ($M_c \approx 2.0–3.0$ karada, açık denizde daha yüksek). | USGS, EMSC, ISC, AFAD (lisans kapısıyla). | **$M_c(x,t)$, Gutenberg–Richter, ST-DBSCAN/HDBSCAN, Omori–Utsu, ETAS ve çok kaynaklı uzlaştırma için en güçlü birincil pencere.** |
| **2010–günümüz** | Yoğun modern ağ; düşük algılama eşiği, zengin kalite metadata'sı (istasyon sayısı, azimutal boşluk, RMS). | En yüksek ($M_c \approx 1.5–2.5$ karada). | Tüm sağlayıcılar. | Yüksek çözünürlüklü mikrosismisite, 2017 Bodrum–Kos ve 2020 Sisam–İzmir artçı sekans analizleri için ideal; tek başına uzun dönem PSHA için kısa. |

> **EQ-0 Önerisi:** **İki katmanlı tarihsel strateji**: (1) Birincil istatistiksel analiz ve modelleme penceresi olarak **2000–günümüz** (yüksek yoğunluklu alt pencere: **2010–günümüz**), (2) Büyük deprem ($M \ge 5.0$) tektonik bağlam katmanı olarak **1970–günümüz** (veya ISC-GEM referanslı **1900–günümüz**). EQ-0 kapsamında büyük tarihsel katalog indirmesi yapılmamıştır.

---

## 3. Bilimsel Analiz Yöntemleri Değerlendirmesi

### 3.1 Temel Sismoloji
- **Magnitude-Frequency Distribution (MFD):** Kümülatif ve artımlı (incremental) dağılımlar ayrı raporlanır; magnitüd türü (`Mw`, `ML`, `mb`, `Ms`) bazında katmanlandırılır.
- **Derinlik Dağılımı:** Sabitlenmiş derinlikli olaylar (`depth_fixed`) gerçek derinlik histogramından ayrılır; `null` derinlikler sıfır olarak kodlanmaz.
- **Olaylar Arası Süre (Inter-event time), Mekânsal Yoğunluk, Zamansal Sismisite Hızı ve Kümülatif Olay Sayısı:** Yalnızca $M \ge M_c$ alt kümesi üzerinde hesaplanır ve ağ değişikliği kırılma noktalarıyla birlikte yorumlanır.

### 3.2 Gutenberg–Richter Parametre Kestirimi
- **Formülasyon:** $\log_{10} N(M \ge m) = a - b m$.
- **Kestirici:** Aki–Utsu Maksimum Olabilirlik Kestiricisi (MLE) ve gruplanmış/yuvarlanmış magnitüd düzeltmesi ($\Delta M / 2$, genellikle $0.05$):
  $$\hat{b} = \frac{\log_{10} e}{\bar{M} - (M_c - \Delta M / 2)}$$
- **Belirsizlik:** Shi & Bolt analitik standart hatası ve parametrik olmayan **bootstrap güven aralıkları** (Woessner & Wiemer, 2005; Marzocchi & Sandri, 2003).
- **Bilimsel Sınır:** $b$-değeri değişimleri tek başına yaklaşan büyük depremin kanıtı olarak sunulamaz (Marzocchi vd., 2020).

### 3.3 Katalog Tamlığı ($M_c$) Analizi
- **Yöntemler:** Maximum Curvature (MAXC — hızlı ancak $M_c$'yi sistematik olarak 0.2–0.3 düşük kestirebilir), Goodness-of-Fit Test (GFT %90 / %95 — Wiemer & Wyss, 2000) ve $M_c$ by $b$-value Stability (MBS — Cao & Gao / Woessner & Wiemer, 2005) birlikte değerlendirilir.
- **Zamansal ve Mekânsal Tamlık:** Kayan pencere $M_c(t)$ ve komşuluk/grid tabanlı $M_c(x)$ hesaplanır; ağ tespit kapasitesi değişimleri (ör. 2005–2010 AFAD istasyon genişlemesi, büyük ana şok sonrası kısa süreli tamlık düşüşü / short-term aftershock incompleteness — STAI) açıkça belgelenir.

### 3.4 Artçı Deprem Araştırması ve Küme Ayrıştırma (Declustering)
- **Modified Omori–Utsu Yasası:** $n(t) = K / (t + c)^p$ (Utsu vd., 1995); MLE ile $K, c, p$ ve belirsizlikleri kestirilir.
- **Båth Yasası:** En büyük artçı ile ana şok arasındaki ortalama fark ($\Delta M \approx 1.2$, Shcherbakov & Turcotte, 2004 modifiye formu).
- **Declustering (Arka Plan / Küme Ayrımı):** Gardner & Knopoff (1974) pencere yöntemi, Reasenberg (1985) kümeleme ve Zaliapin & Ben-Zion (2013) en yakın komşu (nearest-neighbor) ayrıştırması karşılaştırılır.
- **ETAS (Epidemic-Type Aftershock Sequence — Ogata, 1988, 1998):** Zamansal ve mekânsal-zamansal kendi kendini uyaran nokta süreci. **Fizibilite:** `EQ-6` aşamasında araştırma amaçlı uygulanabilir; ancak sonuçlar tamamen **olasılıksal**, tamlık eşiğine ($M_c$), sınır etkilerine ve çekirdek varsayımlarına bağımlıdır.

### 3.5 Mekânsal ve Mekânsal-Zamansal Analiz
- **Yoğunluk Tabanlı Kümelendirme:** DBSCAN (sabit $\epsilon$), HDBSCAN (değişken yoğunluklu hiyerarşik kümeleme — Campello vd., 2013) ve ST-DBSCAN (mekânsal + zamansal eşik — Birant & Kut, 2007).
- **Süreklilik ve Fay İlişkisi:** Kernel Density Estimation (KDE), mekânsal otokorelasyon (Moran's $I$), aktif fay segmentlerine jeodezik uzaklık (fault proximity) ve hiposantr derinlik kesitleri.
- **Bilimsel Sınır:** İstatistiksel kümelenme, tektonik nedensellik veya yaklaşan büyük deprem kanıtı değildir.

### 3.6 Sismik Tehlike (Seismic Hazard)
- **Parametreler:** PGA, PGV, spektral ivme ($S_a(T)$), geri dönüş periyodu ($T_R = 43, 72, 475, 2475$ yıl — TBDY 2018 DD-4..DD-1), aşılma olasılığı.
- **PSHA & GMM:** Cornell (1968), McGuire (1995), Akkar vd. (2014, 2018), Şeşetyan vd. (2018), Demircioğlu vd. (2018), ESHM20 (Danciu vd., 2021, 2024). Zemin etkileri ($V_{S30}$) olmadan anakaya (reference rock, ör. $V_{S30} = 760$ veya $800\text{ m/s}$) değerleri yerel zemin amplifikasyonu gibi sunulmaz.
- **Tehlike–Risk Ayrımı:** Nüfus, yapı stoku ve kırılganlık verisi olmadan risk skoru üretilmez.

---

## 4. İleri Araştırma Yöntemleri Fizibilite Karşılaştırması

EQ-0 kapsamında hiçbir model eğitilmez. Aşağıdaki matris `EQ-4` – `EQ-6` aşamaları için bilimsel fizibiliteyi özetler:

| Aday Yöntem | Araştırma Sorusu | Gerekli Veri | Min. Örneklem Yeterliliği | Baseline | Validation Strategy | Belirsizlik | Bilimsel Sınırlama | Hesaplama Maliyeti |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Poisson Seismicity Baseline** | Sabit hız varsayımı bölgesel sismisiteyi ne kadar açıklar? | $M \ge M_c$ declustered katalog | $\ge 100$ olay | Homojen Poisson | Zamansal holdout, log-likelihood, N-test | Analitik Poisson CI | Artçı kümelenmesini yakalamaz | Çok düşük |
| **ETAS (Temporal & Spatiotemporal)** | Kendi kendini uyaran nokta süreci kısa/orta vadeli hız kestirimini ne kadar iyileştirir? | $M \ge M_c$ tam katalog (zaman, konum, $M$) | $\ge 500$ olay ($M \ge M_c$), sekans içi $\ge 100$ | Homojen Poisson + Omori–Utsu | CSEP tarzı ileriye dönük/kronolojik pencere (N/S/M/L-testleri) | Parametre kovaryansı + simülasyon zarfı | STAI, sınır etkisi, $M_c$ duyarlılığı | Orta (CPU) |
| **Statistical Anomaly Detection** | Sismisite hızı ($Z$-value, $\beta$-statistic) değişimleri hangi katalog/ağ artefaktlarından kaynaklanır? | Çok dönemli katalog + $M_c(x,t)$ | $\ge 5$ yıl sürekli kayıt | Sabit hız + ağ değişikliği kontrolü | Tarihsel katalog kırılma ve ağ değişikliği karşılaştırması | Permütasyon / çoklu test düzeltmesi (FDR) | Çoklu hipotez yanlılığı (Marzocchi vd., 2020); tahmin kanıtı değil | Düşük |
| **Bayesian Seismicity Models** | Az olaylı alt-bölgelerde $b$-değeri ve aktivite hızı belirsizliği nasıl nicelleştirilir? | $M \ge M_c$ katalog + bölgesel önsel | Alt-bölge başına $\ge 30–50$ olay | MLE (Aki–Utsu) | Posterior predictive check | Tam posterior dağılım | Önsel (prior) seçimine duyarlılık | Orta (MCMC) |
| **Spatiotemporal Point Process (Non-ETAS / Cox)** | Fay yakınlığı ve derinlik özellikleri arka plan sismisite yoğunluğunu nasıl açıklar? | Katalog + aktif fay geometrisi | $\ge 500$ olay | Homojen mekânsal Poisson / KDE | Mekânsal-zamansal çapraz doğrulama | Bootstrap / posterior | Fay envanteri eksikleri | Orta |
| **Catalogue-Based ML (Açıklanabilir Sınıflandırma / Kümeleme)** | Ana şok–artçı sınıflandırması veya katalog anomali/kalite bayraklaması iyileştirilebilir mi? | Zengin katalog öznitelikleri | $\ge 2.000$ etiketli/uzlaştırılmış olay | Gardner–Knopoff / Zaliapin–Ben-Zion | Olay-grubu bazlı kronolojik split (sıfır leakage) | Kalibre olasılık + OOD | **Kesin deprem tahmini yasak**; yalnızca katalog analizi/sınıflandırması | Düşük–Orta |
| **Graph-Based Fault Research** | Deprem kümeleri ile aktif fay segment ağı arasındaki topolojik ilişki nedir? | Uzlaştırılmış katalog + GEM/MTA fay grafı | $\ge 500$ olay + fay segmentleri | En yakın mesafe (Euclidean/geodesic) | Bilinen büyük sekanslarla (2017 Bodrum–Kos, 2020 Sisam) doğrulama | Konum hata elipsi propagasyonu | Yüzeye çıkmayan (kör) faylar ve derinlik belirsizliği | Düşük–Orta |
| **Ground Motion Modelling (Senaryo / GMM)** | Bilinen bir tarihsel deprem için GMM sarsıntı kestirimi ShakeMap ile ne kadar tutarlıdır? | Kaynak parametreleri + GMM (Akkar vd., 2014) + $V_{S30}$ | Referans senaryo + istasyon/ShakeMap verisi | Bölgesel GMPE medyanı | Tarihsel ShakeMap / kayıtlı PGA kalıntı analizi | İçi ($\phi$) ve arası ($\tau$) standart sapma | Zemin $V_{S30}$ verisi eksikliği; mühendislik tasarım belgesi değil | Düşük |

---

## 5. Aday Araştırma Hipotezleri (Modüle Özel — Kullanıcı Onayı Bekler)

Aşağıdaki aday hipotezler **mevcut orman yangını ana tez hipotezlerine (`H1–H6`) eklenmemiştir**; deprem modülü için ayrı, test edilebilir, ölçülebilir ve yanlışlanabilir bilimsel önerilerdir:

- **EQ-H1 (Çok Kaynaklı Uzlaştırma):** USGS, EMSC, ISC (ve lisans onayı sağlanırsa AFAD) kataloglarının tolerans tabanlı ve belirsizlik farkındalıklı uzlaştırılması, tek sağlayıcı kataloğuna kıyasla $M \ge 3.0$ olay envanteri kapsamını istatistiksel olarak anlamlı düzeyde artırırken yanlış birleştirme (false merge) oranını $< \%1$ düzeyinde tutar.
- **EQ-H2 (Katalog Tamlığı Heterojenliği):** Ege ve Doğu Ege bölgesinde katalog tamlık büyüklüğü $M_c(x, t)$, 2000–2025 döneminde hem zamansal (ağ yoğunlaşması) hem mekânsal (kara vs. açık deniz) olarak $\ge 0.5$ magnitüd biriminden fazla değişir; bu heterojenlik düzeltilmeden yapılan dönemler arası sismisite hızı kıyaslamaları sahte artış trendi üretir.
- **EQ-H3 (Mekânsal-Zamansal Kümelendirme ve Aktif Fay İlişkisi):** ST-DBSCAN / HDBSCAN ve Zaliapin–Ben-Zion ayrıştırmasıyla elde edilen yüksek yoğunluklu deprem kümeleri, rastgele (Poisson) dağılıma kıyasla bilinen aktif fay segmentlerine (GEM GAF-DB / izinli MTA) anlamlı derecede daha yakındır; ancak açık deniz ve derin odak belirsizliği bu eşleşmeyi zayıflatır.
- **EQ-H4 (Artçı Deprem Modelleri vs. Baseline):** Büyük Ege sekanslarında (ör. 2017 Bodrum–Kos $M_w$ 6.6 ve 2020 Sisam–İzmir $M_w$ 7.0) Modified Omori–Utsu ve ETAS modelleri, kronolojik değerlendirmede homojen Poisson baseline'ına göre istatistiksel olarak anlamlı log-likelihood kazancı sağlar; ancak ana şok sonrası ilk saatlerdeki tamlık düşüşü (STAI) parametre belirsizliğini belirgin biçimde artırır.
- **EQ-H5 (Belirsizlik Farkındalıklı Bilimsel Sunum):** Magnitüd türü ayrımı, konum/derinlik hata aralıkları, $M_c$ eşiği ve `official_warning=false` sınırlarının API ve arayüz sözleşmelerinde zorunlu kılınması, katalog ve tehlike çıktılarının deterministik tahmin veya risk skoru olarak yanlış yorumlanma olasılığını ölçülebilir denetim kontrol listeleriyle azaltır.
