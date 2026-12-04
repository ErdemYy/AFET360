# EQ-FI · ESHM20 ve senaryo yer hareketi

ESHM20 tablosu 3 IMT × 2 dönüş periyodunda ayrı eğri ve raster kullanılabilirliği gösterir. PGA ve SA[0.20s] için sekiz doğrulanmış COG vardır. SA[1.00s] sayısal eğrileri kullanılabilir, raster ürünü `BLOCKED_UPSTREAM` durumunda kalır. Kaynak, referans kaya koşulu (Vs30 = 800 m/s), sürüm, atıf ve CC-BY-4.0 görünürdür.

Eğriler 24 kayıtlık sayfalar, AOI, IMT, epistemik özet ve yerli düğüm seçimiyle açılır. Eğri kaydının 25 kaynak noktası kullanılır. Log eksenler pozitif değerleri alır. Özgün `poe_50yr` ve kayıtlı Poisson yıllık olasılık, yıllık oran ve dönüş periyodu ayrı niceliklerdir. 475/2475 nominal etiketleri kesin kaynak periyodu ile birlikte gösterilir. Epistemik kantiller kaynağın model topluluğuna aittir.

MapLibre TileJSON kapsam ve renk duraklarını okur. Arayüzdeki PNG URL’si aynı origin BFF’sine gider. Dondurulan backend sözleşmesinde PNG z4–11 aralığında çalışır. NoData şeffaf, nokta sorgusunda `null` olur. Ekran projeksiyonu kaynağın 0,1° yerli çözünürlüğünü korur. Nokta örnekleme gerçek raster konumunu ve olanak varsa yerli hücre merkezini gösterir. Klavye erişimi için enlem/boylam formu vardır.

ASB14 GMM senaryoları ayrı bölümde korunur. Referans kaya, R_JB_KM, medyan, P16/P84, sigma ve bilimsel geçerlilik kayıtları mevcut senaryodan gelir. Eksik veya geçersiz model koşullarında sayısal sarsıntı üretilmez. ESHM20 ve GMM araştırma ürünleridir. Bina riski ve gözlenen sarsıntı ayrı veri ve değerlendirme gerektirir.
