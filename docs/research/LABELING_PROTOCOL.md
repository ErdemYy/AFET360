# Etiket ve gözlem protokolü

Birim, `grid_id / issue UTC / horizon / label_version`. Pozitif hedef, beklenen gözlem protokolü altında `[t,t+h)` içinde ilk kez görülen uygun VIIRS kümesidir. Edinim zamanı tutuşma zamanı olarak kullanılamaz. Veri sağlayıcısının tespiti sonradan raporlaması, label maturation penceresinde ayrı kaydedilir. MODIS bağımsız duyarlılık kontrolüdür. Sensörler tek toplama içinde koşulsuz eşit kabul edilmez.

| Durum | Atama |
| --- | --- |
| POSITIVE | İlk uygun edinimi pencereye düşen küme ve kalite/maske kabulü |
| OBSERVED_NEGATIVE | Yeterli kullanılabilir gözlem fırsatı var ve yeni uygun küme yok |
| UNKNOWN | Gözlem fırsatının kendisi bilinmiyor veya sürüm/etiket kararı henüz olgunlaşmadı |
| INSUFFICIENT_OBSERVATION | Swath/quality mask var, kapsama veya örnekleme eşiği yetersiz |
| EXCLUDED_NON_WILDFIRE_SOURCE | Tekrarlayan endüstriyel ısı, doğrulanmış tarımsal yakma veya başka aday sınıf, kanıt koduyla |

## Küme ve kapsama

- Önce koordinat, edinim, sensör, confidence ve ürün revizyonunu normalize et. Aynı ürün/edinimin kopyalarını kimlikle ayıkla. Termal anomali kaynak filtresini eğitim döneminden veya zaman açısından izinli dış envanterden al.
- Ortak projeksiyonda mesafe ve zaman eşiğiyle bağlantılı bileşen baseline. Ayrı mekân/zaman ölçekli DBSCAN ve değişken sensör yoğunluğunda ayrılma/ birleşme incelemesi ikinci adaydır. Küme zincirlenmesi, bitişik yangın birleştirme ve olay söndürülüp yeniden tutuşma için elle etiketli küçük örnekle denetlenir. Eşikler eğitim/validasyonla seçilir.
- Her kümenin ilk edinimi ve ilk hücresi deterministik belirlenir. Daha sonraki geçişlerden aynı kümeye ait tespitler yeni olay sayılmaz. Küme tüm split'lerde tek gruptur. Devam eden olay geçmişi bilinmiyorsa olay sınırı UNKNOWN flag taşır.
- VIIRS L2 swath fire mask ve geolocation ile hücre üzerinde gözlenebilir piksel oranı ve gün/gece fırsat sayısı çıkarılır. Bulut/invalid/NoData hariç. Coverage hesabının duyarlılığı sensör görüş açısı ve geçiş saatine göre raporlanır. FIRMS nokta listesinde tespit yokluğu tek başına negatif kanıtı oluşturmaz.
- OBSERVED_NEGATIVE eşikleri ve pencere içi asgari geçiş sayısı eğitim verisinde önceden kaydedilir. Pencere sonu raporlama gecikmesi sonra etiket dondurulur. NRT→standard değişimi yeni sürümdür. OGM eylem kayıtları olay bazında izinle erişilebilirse ayrı tutuşma/gerçek olay hedefi tasarlanır.

5/10 km hücre sınırına yakın konumlar bir tampon analizine ve farklı küme eşiklerine tabi. Kullanılan maskeler elde edilemezse OUTCOME_UNKNOWN oranı raporlanır ve denetimli negatif sınıf için kapı kapanır. [Kaynaklar](DATASET_STRATEGY.md) · [VIIRS algoritması](https://doi.org/10.1016/j.rse.2013.12.008)
