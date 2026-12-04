# Bilimsel grafik tasarım sistemi

Grafikler araştırma temasının vurgu, büyüklük, derinlik, sınırlı veri ve yüzey tokenlarını kullanır. Yatay/düşey eksen, birim, yerelleştirilmiş tick, ızgara, lejant ve işaret açıklaması her çizimde aynı bileşenden gelir. Nokta üzerinde gösterilen değerler klavyeyle açılabilen semantik tabloda bulunur. Veriler animasyonla değiştirilmez. Genişlik kapsayıcıya bağlıdır. Veri tablosu kendi bölgesinde kayar.

Sıfır logaritmik eksende çizilmez, tabloda korunur. Eksik değer `—` ile ve çizgide kesintiyle gösterilir. Zamansal Mc çok pencereli olduğunda yalnız kayıtlı nokta gösterir. Grafiklerin kökeni etkin run kimliği, UTC pencere, örneklem ve hash ile üst bilgi ve yöntem panellerinde izlenir. %95 aralıkları kayıtlı alt/üst sınır ve örnekleme yöntemiyle gösterilir. Parametreler yeterliyse GR uyumunun biçimi ve kapsamı lejantta açıklanır.

Yerel araştırma verilerinde dışa aktarma denetimi sunulmaz. Yeni grafik paketi eklenmedi. MapLibre mevcut bağımlılıktır.
