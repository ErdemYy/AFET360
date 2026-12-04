# EQ-FI · Bilimsel laboratuvarlar

## Sismisite ve kümelendirme

Tinti–Mulargia ayrık MLE kaydı analiz ve snapshot kimliği ile açılır. Eş örneklem, Mc, büyüklük ailesi, dilim genişliği ve referans b değeri Aki–Utsu karşılaştırmasını sınırlar. Zamansal Mc, kayıtlı tahminciye ve UTC penceresine göre ayrı noktalar, örneklem ve geçerlilik sütunları gösterir. ISC bülten gecikmesi görünürdür.

Yaklaşık HDBSCAN çalışma seçicisine eklendi. Küme üyeleri/gürültü seçilen çalışmadan 250 noktalık sayfalarla alınır. Genişletilmiş denetçi kayıtlı büyüklük ve derinlik dağılımlarını, fay mesafesi desteğini ve mevcut çalışma parametrelerini sunar. Ege 2.000 olay benchmark’ında ARI 0,9850, AMI 0,9897. Büyük kohorta ilişkin özdeşlik çıkarımı yapılmaz. Ege ST-DBSCAN için iki kayıtlı fay null modeli ve EQ-H3 kısmi destek kanıtı ayrı satırlardadır.

## Artçı

Beş kohort dört ana şok içerir. Sisam 70 km v2, aynı ana şokun 60 km/184 olaylık önceki örneğinden ayrı bir kohorttur. Harita onaylı ana şok, uygun aday, Mc altı ve büyüklüğü eksik üyeleri ayırır. Arama yarıçapı seçim geometrisidir.

Günlük ve üç günlük seriler 90 günü, altı saatlik seri 14 günü kapsar. Gözlenen olay sayısı ile olay/gün kendi süre paydasıyla ayrı gösterilir. Onaylı Omori parametrelerinden 0,1–30 günlük eğitim aralığında çizilen model hızı, aynı kohortun gözlem oranı ile karşılaştırılır. Omori ortak NHPP bootstrap çalışması 0,1–90 gün için ayrı bir araştırma uyumu kullanır. 25 noktadaki p05–p95 bant parametre belirsizliği alanıdır.

Retrospektif holdout `(30, 90]` gün ve koşullu bir adım olabilirliktir. STAI ampirik tanı ve parametrik düzeltme fizibilitesi ayrı, duyarlılıkta geçersiz kayıtlar görünürdür. Denizli yetersiz örneklem, Midilli ve Sisam süperkritik ETAS reddi ile sunulur. Reasenberg fizibilite kaydı, Gardner–Knopoff ve Zaliapin–Ben-Zion sonuçlarından ayrıdır.
