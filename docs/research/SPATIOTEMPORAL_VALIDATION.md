# Mekânsal-zamansal doğrulama

**Estimand** birincil, aynı bölgenin ileri zamandaki yeni VIIRS kümesidir. Blok içi korelasyon ve aynı kümeye ait birden çok satır bağımsız gözlem sayılmaz. Ayrı mekânsal test ve farklı bölge transferi ayrı tahmin problemi olarak gösterilir.

1. Önce snapshot'ta etiket/kapsama olgunlaşmasını ve sezon tamamlığını kilitle. Eğitim en eski uygun sezonlar, iç validasyon sektörleri daha yeni ancak tutulmuş testten önce. Aday kilitli zaman testi en yeni iki uygun tam sezon. Veri yetmezse ileriye dönük kayıt ve INSUFFICIENT_DATA. Bir 10 km nominal grid ve blok haritası sürümlenir.
2. Model/hiperparametre seçimi, eğitimde rolling-origin ve mekânsal blok tamponlu iç fold ile. Kalibratör/karar eşiği için ayrı ileri zaman kalibrasyon split'i veya nested out-of-fold tahmin. Forecast archive ile retrospektif reanalysis eşleştirilmiş ortak örnekler.
3. Olay kümelerini grup olarak ayır. Farklı splits arasındaki olay kimliği kesişimi sıfır. En uzun 72 saat hedef penceresi ve ilgili label/feature gecikmesi için daha büyük purge/embargo uygula. Aynı toplamsal pencerenin girdileri, hedef etiketi ve sezonsal geçmiş özellikleri birlikte kontrol edilir.
4. Eğitimdeki bağımlılık ölçeğine göre spatial buffer ve blok; örnek sayısı küçükse birden çok blok adayı yalnız eğitimde. Aynı meteoroloji grid girdisini paylaşan 5 km komşuları birlikte gruplandır. Tutulmuş bölgede preprocess ve model tuning sıfır.
5. H4 transferde Muğla dışı hiçbir etiketle sıfır-uyarlama sonucu ayrı. Yerel model ve adaptasyon için önceden ayrılmış tarih/bölge altkümesi kullan; dış test aynı kalır. İzmir, Aydın, Antalya ve Çanakkale sadece yeterli erişim ve kapsama sonrası.

Karşılaştırmalar aynı kilitli grid/issue/ufuk ve label manifestinde, sezon ve coğrafi blokla eşleştirilmiş bootstrap veya blok permütasyonla. Yaygınlık, bağımsız olay sayısı, kapsama ve dış dağılım her fold'da. Belirsizlik CI için çok az blok olduğunda betimleyici sınırlar raporla. Test üzerinde model, eşik veya blok boyutu seçilmez. [Roberts ve ark.](https://doi.org/10.1111/ecog.02881) · [Meyer ve Pebesma](https://doi.org/10.1111/2041-210X.13650)
