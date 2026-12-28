# Araştırma sonuçlarının kullanılabilirliği

İzole DB üç sismisite ve üç kümelendirme çalışması sağlıyor. Seçim yalnız API’deki çalışmaları kapsar. Daha geniş arşivdeki özetler `ARCHIVE_SUMMARY_ONLY` olarak belgelenir. Seçilen çalışmaya ait boş kayıt `NOT_PERSISTED_IN_DB` olarak gösterilir. API sözleşmesi veya bağlantı hatası bağımsız hata durumudur.

| Alan | İzole çalışma zamanı |
| --- | --- |
| Gutenberg–Richter | Aki–Utsu ve kayıtlı bootstrap aralıkları. Tinti–Mulargia için kalıcı API alanı görülmedi. |
| Zamansal Mc | Seçili snapshot başına tek kalıcı dönem. Boş zamanlara interpolasyon uygulanmaz. |
| Kümeler | Üç kayıtlı run. Bilimsel merkez, üye kimliği/rolü ve sayfalama var. Üye olay veya gürültü geometrisi yok. |
| HDBSCAN | 2.000 olay için kesin Prim. Arşivdeki yaklaşık büyük çalışma seçilebilir DB kaydı olarak görülmedi. |
| Kararlılık | Tam Ege ST-DBSCAN çalışmasında bir parametre değişikliği sonucu. |
| KDE ve Moran | Ege için kayıtlı snapshot/AOI çalışma sonuçları. KDE hücre merkezi grid kaydı var. |
| Fay–küme | Tam Ege ST-DBSCAN çalışmasına bağlı tek kayıtlı null model. Arşivde değerlendirilen ikinci null model bu API’de sunulmuyor. |

Eksik çalışma, ikinci null model, kalıcı Tinti–Mulargia alanı, çalışma kimliğine bağlanan mekânsal istatistik ve üyelik geometrileri ayrı backend kapsamıdır. Otomatik dış veri toplama kapalıdır. ISC katkılı türevler açık yerel çalışma ayarı ve loopback sınırıyla korunur.
