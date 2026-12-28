# Artçı Deprem Laboratuvarı mimarisi

`/earthquake/aftershocks` ortak AFET360 başlığını, araştırma menüsünü, TR/EN tercihlerini, tema tokenlarını ve EQ-8C laboratuvar bileşenlerini kullanır. İlk görünümde kayıtlı adaylar uygun örneklem sayısına göre sıralanır. `snapshot` bağlantı parametresi diğer araştırma ekranlarından aktarılır ve kullanıcı filtresini korur. Aynı ana şok kimliğine bağlı büyüklük kohortları tek fiziksel dizi olarak sayılır.

Dizi detayının ve modellerin kimliği ayrı doğrulanır. Detay, seçili dizi kimliği, ana şok, veri kesiti, AOI, büyüklük eşiği ve girdi hash’iyle eşleşir. Model cevabı veri kesiti ve dizi anahtarına bağlanır. Dış kayıt kimliği, iç kayıt kimliği, sürüm ve mevcut kohort metadata’sı örtüşmelidir. Yanıtlar dizi değişiminde iptal edilir ve yeni seçim kendi bileşen ağacında açılır.

Next.js BFF, mevcut laboratuvar rotasında `aftershocks` alt yolunu salt okunur ve sınırlandırılmış uçlara eşler. Loopback hedefi, yerel açık ayar ve özel `no-store` politikası ortaktır. Çalışma kayıtları her uçta en çok 200 satırla, GEM yüzey izleri kırpılmış bbox ve en çok 500 segmentle sınırlanır. Bilimsel zarf aynı origin içinde tekrar doğrulanır.

Harita MapLibre laboratuvar bileşenini kullanır ve görünüm alanına yaklaşınca yüklenir. Ana şok, AOI sınır kutusu, jeodezik arama yarıçapı ve isteğe bağlı GEM katmanı ayrı semantik taşır. Ana şok derinliği eşleşen kanonik kayıttan gösterilir. Bileşen değişiminde harita ve istek kaynakları kapatılır. [API kullanılabilirliği](EARTHQUAKE_AFTERSHOCK_API_AVAILABILITY.md) · [Tasarım sistemi](EARTHQUAKE_FRONTEND_DESIGN_SYSTEM.md)
