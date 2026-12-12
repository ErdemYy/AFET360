# AFET360 — Sel ve Taşkın Bilimsel Hipotez Çerçevesi (FL-H1 – FL-H7)

**Sürüm:** 1.0 (Phase FL-0)  
**Tarih:** 12 Aralık 2026  
**Durum:** Aday bilimsel hipotezler (FL-0'da hiçbir hipotez test edilmemiş veya kanıtlanmamıştır; testler FL-5..FL-7 fazlarında gerçekleştirilir).

---

## 1. Hipotez Sınıflandırma Özeti

| ID | Öncelik Sınıfı | Kısa Başlık | İlgili Faz |
| --- | --- | --- | --- |
| **FL-H1** | `PRIMARY` | Arazi + hidrolojik bağlantılılık (HAND/TWI/akış birikimi) temelli duyarlılık modelinin basit yükseklik/eğim referanslarına üstünlüğü | FL-5 |
| **FL-H2** | `PRIMARY` | Öncül yağış ve toprak neminin anlık yağışa kıyasla taşkın öngörü/olay görevlerinde ölçülebilir iyileşme sağlaması | FL-5 / FL-6 |
| **FL-H3** | `PRIMARY` | Havza-bilinçli mekânsal doğrulamanın rastgele mekânsal bölünmeye kıyasla daha gerçekçi genelleme tahmini vermesi | FL-5 / FL-7 |
| **FL-H4** | `SECONDARY` | Tamamlayıcı uydu gözlemlerinin (SAR GFM/S1 + optik/JRC/CEMS) uygun gözlem koşullarında tarihsel taşkın yayılımını iyileştirmesi | FL-4 |
| **FL-H5** | `PRIMARY` | Kalibre edilmiş olasılıksal modellerin kalibre edilmemiş çıktılara kıyasla daha güvenilir belirsizlik tahmini sunması | FL-7 |
| **FL-H6** | `DATA_CONTINGENT` | Seçili doğrulanmış havzalarda hidrolojik debi öngörülerinin kalıcılık (persistence) ve mevsimsel klimatoloji referanslarını aşması | FL-6 / FL-7 |
| **FL-H7** | `EXPLORATORY` | Model performansının Türkiye'nin farklı iklim, topografya ve hidrolojik bölgeleri arasında anlamlı biçimde farklılaşması | FL-7 |

---

## 2. Ayrıntılı Hipotez Sözleşmeleri

### FL-H1 (`PRIMARY`) — Hidrolojik Bağlantılılık Bilinçli Duyarlılık
- **Araştırma Sorusu:** HAND, akış birikimi, TWI, nehir uzaklığı, toprak geçirgenliği ve arazi örtüsünü birleştiren bir duyarlılık modeli, yalnızca mutlak yükseklik + eğim veya tek değişkenli HAND eşiği referanslarını havza-dışı doğrulamada anlamlı biçimde geçer mi?
- **Sıfır Hipotezi ($H_0$):** Çok değişkenli duyarlılık modeli ile basit arazi/HAND referansı arasında PR-AUC ve Brier Score farkı $\le 0$'dır.
- **Alternatif Hipotez ($H_1$):** Çok değişkenli model, havza-dışı (leave-basin-out) testte istatistiksel olarak anlamlı daha yüksek PR-AUC ve daha düşük Brier Score üretir.
- **Hedef Değişken:** Gözlemlenmiş tarihsel taşkın yayılımı / doğrulanmış taşkın olayı (`OBSERVED_POSITIVE` vs. doğrulanmış `OBSERVED_NEGATIVE`).
- **Gerekli Veri Setleri:** Copernicus DEM GLO-30, MERIT Hydro, ESA WorldCover 2021, SoilGrids 2.0, CEMS/GFM/GFD taşkın yayılımı.
- **Referans (Baseline) vs. Aday Model:** Yükseklik+Eğim Lojistik Regresyon ve tekil HAND eşiği vs. Regularize Lojistik Regresyon, GAM, Random Forest, LightGBM/XGBoost.
- **Doğrulama ve Metrikler:** Havza-bazlı blok CV (leave-basin-out); PR-AUC, ROC-AUC, Brier Score, ECE; eşleştirilmiş blok bootstrap (1000 tekrar, %95 güven aralığı).
- **Karıştırıcılar ve Sızıntı Riski:** Uydu gözlem kapsama yanlılığı, komşu piksel sızıntısı, JRC kalıcı su maskesinin ihmal edilmesi.
- **Asgari Kanıt ve Red Koşulu:** En az 3 bağımsız pilot havzada %95 bootstrap GA sıfırın üzerinde değilse veya kalibrasyon bozuluyorsa $H_1$ reddedilir.

### FL-H2 (`PRIMARY`) — Öncül Yağış ve Toprak Nemi Katkısı
- **Araştırma Sorusu:** 3/7/14/30 günlük öncül yağış birikimi (API) ve öncül toprak nemi (ERA5-Land `swvl1–3`), yalnızca olay günü/saati yağışına kıyasla taşkın olay tespiti ve debi eşik aşımı öngörüsünü iyileştirir mi?
- **Sıfır ($H_0$) / Alternatif ($H_1$):** Öncül hidrometeorolojik özelliklerin eklenmesi, zamansal holdout üzerinde PR-AUC, KGE veya CRPS'de anlamlı iyileşme sağlamaz ($H_0$) / sağlar ($H_1$).
- **Hedef Değişken:** Olay-günü taşkın oluşumu veya GloFAS/AGİ yüksek akım eşik aşımı.
- **Gerekli Veri Setleri:** CDS ERA5-Land, GPM IMERG (olay pencereleri), GloFAS v4, tarihsel taşkın kataloğu.
- **Doğrulama ve Sızıntı Riski:** Sıkı zamansal holdout (gelecek yağışı ve olay sonrası günler kesinlikle dışlanır); ablasyon deneyi (`anlık yağış` vs. `anlık + öncül nem/yağış`).
- **Red Koşulu:** Zamansal holdout'ta ablasyon farkı gürültü bandı içinde kalırsa veya yalnız reanaliz yumuşatması nedeniyle ekstrem ani sellerde sinyal kaybolursa $H_1$ reddedilir.

### FL-H3 (`PRIMARY`) — Havza-Bilinçli Mekânsal Doğrulama Gerçekçiliği
- **Araştırma Sorusu:** Rastgele mekânsal bölünme (random spatial split), havza-dışı (basin-aware) ve olay-dışı bölünmeye kıyasla taşkın modellerinin genelleme performansını sistematik olarak şişirir mi?
- **Sıfır ($H_0$) / Alternatif ($H_1$):** Rastgele split ile havza-bazlı split arasındaki performans farkı önemsizdir ($H_0$) / rastgele split sistematik iyimser yanlılık ($\Delta\text{PR-AUC} > 0$) üretir ($H_1$).
- **Doğrulama:** Aynı model ailesi ve veri seti üzerinde 5-kat rastgele CV vs. 5-kat havza-blok CV + olay-bazlı holdout karşılaştırması (Roberts vd. 2017; Ploton vd. 2020).
- **Red Koşulu:** İki strateji arasında sistematik fark gözlenmezse (yalnız düşük mekânsal otokorelasyon durumunda olası) $H_0$ korunur.

### FL-H4 (`SECONDARY`) — Çoklu Uydu Taşkın Yayılımı Rekonstrüksiyonu
- **Araştırma Sorusu:** Sentinel-1 SAR (GFM/RTC) ile optik (Sentinel-2/Landsat) ve kalıcı su maskesinin (JRC GSW) birlikte kullanımı, tekil sensöre kıyasla bağımsız referans haritalarına (CEMS Rapid Mapping) karşı IoU/CSI skorunu artırır mı?
- **Sıfır ($H_0$) / Alternatif ($H_1$):** Çoklu sensör birleşimi tekil SAR'a göre IoU/CSI'da anlamlı artış sağlamaz ($H_0$) / sağlar ($H_1$).
- **Metrikler:** IoU, Dice, CSI, POD, FAR; yalnızca `OBSERVED` pikseller üzerinde (GFM `exclusion_mask` ve bulut maskesi hariç).
- **Red Koşulu:** Kentsel gölge/layover veya bulut örtüsü nedeniyle optik katkı sağlamazsa ya da FAR artarsa $H_1$ reddedilir.

### FL-H5 (`PRIMARY`) — Olasılıksal Kalibrasyon Güvenilirliği
- **Araştırma Sorusu:** Eğitim dışı ayrı kalibrasyon diliminde uygulanan Platt/Isotonic/Temperature kalibrasyonu, ham model skorlarına kıyasla Brier Score, ECE ve güvenilirlik diyagramlarını iyileştirir mi?
- **Sıfır ($H_0$) / Alternatif ($H_1$):** Kalibrasyon sonrası Brier Score ve ECE düşmez ($H_0$) / anlamlı biçimde düşer ($H_1$).
- **Doğrulama:** Üçlü ayrım (`train` / `calibration` / `frozen test`); kalibrasyon test setine sızdırılmaz.
- **Red Koşulu:** Küçük örneklem nedeniyle isotonic aşırı öğrenme yapıp test ECE'sini artırırsa ilgili kalibrasyon yöntemi reddedilir.

### FL-H6 (`DATA_CONTINGENT`) — Hidrolojik Debi Öngörüsü Becerisi
- **Araştırma Sorusu:** Seçili doğrulanmış havzalarda GloFAS topluluk öngörüleri veya kalibre yağış-akış/ML modelleri, kalıcılık (persistence) ve mevsimsel klimatoloji referanslarını 24–72s+ ufuklarda aşar mı?
- **Veri Koşulu:** Gözlenmiş DSİ AGİ debisi temin edilemezse değerlendirme yalnızca **GloFAS-ERA5 reanaliz referansına karşı model-içi beceri** olarak sınırlandırılır ve gerçek akarsu doğrulaması iddia edilmez.
- **Metrikler:** NSE, KGE, CRPS, CRPSS (skill score), pik debi hatası, pik zamanlama hatası.
- **Red Koşulu:** CRPSS $\le 0$ veya KGE kalıcılık referansının altındaysa ilgili ufuk ve havzada $H_1$ reddedilir.

### FL-H7 (`EXPLORATORY`) — Bölgesel Performans Heterojenliği
- **Araştırma Sorusu:** Türkiye'nin farklı hidroklimatik bölgelerinde (dik kıyı Batı/Doğu Karadeniz, geniş ova Meriç, Akdeniz konvektif Antalya/Muğla, kar erimesi baskın Doğu Anadolu) aynı model mimarisinin performansı anlamlı biçimde değişir mi?
- **Doğrulama:** Bölgeler arası çapraz transfer matrisi (train bölge A → test bölge B).
- **Red Koşulu:** Yeterli olay sayısı olmayan bölgelerde çıkarım yapılmaz (`INSUFFICIENT_DATA`).
