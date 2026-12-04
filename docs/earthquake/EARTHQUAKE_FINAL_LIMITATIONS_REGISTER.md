# Deprem modülü · Nihai kısıt sicili

| Alan | Durum | Kullanıcı etkisi |
| --- | --- | --- |
| ESHM20 SA[1.00s] raster | `BLOCKED_UPSTREAM` | Yerel harita yok. Bu IMT için 84 sayısal eğri `VERIFIED_AVAILABLE`. |
| Eski EFEHR portalı | `BLOCKED_TLS_CHAIN` | Yayıncı DOI ve doğrulanmış ETH Zürich hizmeti ayrı kaynak kimlikleriyle izlenir. |
| Parametrik STAI düzeltmesi ve Reasenberg | `FEASIBILITY_ONLY` | Dört yerel STAI kohortunda ampirik tanı kullanılabilir. |
| Denizli | `INSUFFICIENT_SAMPLE` | Ortak bootstrap ve STAI için yetersiz örneklem görünür. |
| Sisam ve Midilli ETAS | `REJECTED_SUPERCRITICAL` | Model geçerlilik sınırı korunur. Holdout ayrı retrospektif kanıttır. |
| ISC katkılı veri | `LOCAL_RESEARCH_ONLY` · kamuya sunum fail-closed | Kamu yayını ayrı hak, kaynak ayrıştırma ve negatif yayın testleri gerektirir. |
| AFAD/KOERI ve MTA | Hak veya HTTPS kapısı kapalı | Ulusal çapraz doğrulama ile yeniden dağıtım kapsamı sınırlıdır. |
| Bağımsız dış bilimsel doğrulama | `NOT_RUN` | Teknik testler modelin ileriye dönük geçerli olduğunu göstermez. |
| Gerçek ekran okuyucu ve fiziksel cihaz | `NOT_RUN` | Edge, Axe, klavye ve emülasyon sonuçları mevcut. Harita erişilebilirliği kısmi. |
| Performans | EQ-FI kapsamı korunur | Atlas filtre medyanı 358 ms, MVT katmanı medyanı 76 ms. Ölçülmeyen etkileşimler için sonuç çıkarılmaz. |
| Atlas görünümü | Ürün sınırı | Histogram tam filtreli katalog, playback yüklü kayıt kapsamı, MVT sınırlı çizim. Muğla DSM yalnız doğrulanmış pilot alanında. |

Araştırma ürünleri `research_only=true`, `official_warning=false`, `official_early_warning=false` ve `as_of_eligible=false` bilimsel sınırları içinde değerlendirilir. Eski uçlardaki zarf alanları farklılık gösterebilir. Arayüz ve BFF davranışı teknik kanıtla değerlendirilir. Deterministik tahmin, operasyonel erken uyarı, ileriye dönük doğrulama ve bina ölçeğinde risk değerlendirmesi kapsam dışıdır.

[Bilimsel sınırlar](../SCIENTIFIC_BOUNDARIES.md) · [EQ-FI kabul matrisi](../reports/EQ_FI_ACCEPTANCE_MATRIX.md)
