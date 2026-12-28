# Mekânsal Kümelendirme

`/earthquake/clustering` kayıtlı çalışma listesini ve seçili çalışma ayrıntısını ayrı uçlardan okur. İlk seçim, etkin snapshot içindeki en geniş örneklemdir. Harita, küme ve üye yanıtları aynı çalışma kimliğiyle sınırlandırılır. Sunucu üyelik ucu kararlı offset/limit ve dönen kayıt sayısı verir. Sonraki offset bu uçta açıkça dönmediğinden istemci yalnız tam sayfa ve kayıtlı küme üye toplamı desteklediğinde ilerler. Geçerli aralık ve toplam kullanıcıya görünür.

MapLibre katmanı bilimsel merkez noktalarını, kayıtlı AOI görüş kutusunu ve isteğe bağlı lisanslı GEM yüzey izlerini gösterir. Merkez büyüklüğü üye sayısına bağlıdır. API kayıtlı bilimsel gövde geometrisi ve üye/gürültü koordinatı döndürmediği için bu katmanlar açıkça eksik olarak belirtilir. Küme seçimi klavye listesi veya harita üzerinden yapılır.

HDBSCAN yöntem kaydı `EXACT_PRIM_MST` veya mevcut olduğunda `APPROXIMATE_SPARSE_KNN_MST` değerini gösterir. Kesin Prim yolu kayıtlı N ≤ 2.500 örneklemleri içindir. Yaklaşık seyrek komşuluk seçeneği için eşdeğerlik varsayılmaz.

Kararlılık ve fay ilişkisi seçili run kimliğine bağlıdır. KDE ve küresel Moran I API kapsamı snapshot/AOI olduğundan ayrı çalışma olarak sunulur. KDE birimi olay/km²/yıl ve haritada sadece gerçek hücre merkezleri kullanılır. Moran için ağırlık, destek, permütasyonlar ve p değeri görünür. Fay ilişkisi kayıtlı GEM kesitinin yüzey izine iki boyutlu mesafeyi, null modelini, çoklu karşılaştırmayı ve EQ-H3 kısmi destek durumunu verir. Nedensellik gösterilmemiştir.
