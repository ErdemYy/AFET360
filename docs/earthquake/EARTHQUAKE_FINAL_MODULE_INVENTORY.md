# Deprem modülü · Nihai yetenek envanteri

4 Aralık 2026 · **LOCAL_RESEARCH_READY · FROZEN** · Salt okunur canlı API ve kalıcı PostGIS · Bilimsel backend referansı `81086e704056a029a1162bd1cfdc755a90a06680`.

| Yüzey | Doğrulanan canlı ürün | Ayırt edici sınır |
| --- | --- | --- |
| Genel Bakış | Ege `eq2-aegean-v1` 11.026, Muğla açıkları `eq4-mugla-offshore-lowmag-v1` 43.872, v2 48.934 kanonik üyelik | Sayılar ayrı snapshot kapsamına aittir. |
| Atlas | Sunucu filtreleri, kesin sayı, keyset, tam filtreli UTC histogram, yoğunluk, yerel MVT, olay ve fay denetçisi, Muğla DSM | 100 kayıt/sayfa, 1.500 kayıt/tarayıcı. Oynatma yüklü olaylarla sınırlı. MVT z4–14 ve 500/1.500/3.000 olay/karo. Atlas görsel kümesi bilimsel çalışmadan ayrıdır. |
| Sismisite | 3 analiz, 3 Tinti–Mulargia kestirimi, Aki–Utsu karşılaştırması, 30 zamansal Mc kestirim kaydı/pencere satırı | Eş kohort/ölçek, örneklem, UTC pencere ve katalog kısıtları gözetilir. |
| Mekânsal Kümelendirme | 4 çalışma, tam ve yaklaşık HDBSCAN dahil, 26.052 toplam üyelik satırı, üye/gürültü ayrımı ve iki fay null modeli | Aynı olay birden çok çalışmada yer alabilir. Üye görünümü 250 kayıtlık sayfa kullanır. Yakınlık 2B yüzey mesafesidir. |
| Artçı Deprem | 5 kohort, 4 ana şok, 6.656 aday ve 3.898 uygun üyelik, 15 gözlenen seri, 5 retrospektif holdout, 15 ileri bilimsel çalışma | Sisam v2 186 uygun üyelik. İleri çalışmalar 5 STAI + 5 bootstrap + 5 duyarlılık. Ortak NHPP bandı ayrı araştırma uyumudur. |
| Yer Hareketi | 252 ESHM20 eğrisi, 8 COG, PNG ve hücre örnekleme, 3 ASB14 GMM kaydı | SA[1.00s] eğrileri açık, rasterı engelli. Üç GMM kaydının ikisi örnekleyici, biri fail-closed. |
| Bilimsel Yetenekler | 23 yetenek, 9 ana kaynak kapısı ve 82 GET envanteri | Canlı OpenAPI’deki deprem yolları ve HTTP yöntemleri EQ-BE4 sözleşmesiyle eşleşti. Sayısal ESHM20 kaynağı ayrı sicilde. |
| Bilimsel Kaynak Merkezi | 3 snapshot’ta `VERIFIED_LINK`, FK ve manifest kimliği | ISC katkısı yerel araştırmayla sınırlı. Kullanılabilirlik ve dağıtım hakkı ayrı değerlendirilir. |

Kaynaklar, yöntem, geçerlilik, sürüm, zaman ve belirsizlik ilgili ürün görünümünde veya yöntem kaydında izlenir. Sunucu toplamları, çizilen olaylar, katalog-çalışma üyelikleri ve fiziksel ana şok sayıları farklı paydalardır.

[API sözleşmesi](contracts/earthquake_openapi_eq_be4.json) · [Yetenek matrisi](EARTHQUAKE_CAPABILITY_MATRIX.md) · [Sınırlar](EARTHQUAKE_FINAL_LIMITATIONS_REGISTER.md)
