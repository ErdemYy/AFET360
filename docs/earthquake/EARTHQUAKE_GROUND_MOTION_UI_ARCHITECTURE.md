# Yer Hareketi Araştırmaları arayüz mimarisi

`/earthquake/ground-motion`, AFET360 araştırma kabuğunda yer alır. Veri seti kimliği ve katalog ölçütü, GMM senaryo kimliğinden bağımsız seçilir. Tehlike metadata satırları aynı veri seti anahtarı ve ölçütle eşleşmelidir. GMM’nin kaynak kesiti ve sürümü doğrudan senaryo kaydından gelir.

Laboratuvar BFF’sinin `research` dalı donmuş GET yollarını, sabit sayfa limitlerini, döngüsel yerel hedefi, açık yerel araştırma anahtarını ve `private, no-store` davranışını kullanır. Şema doğrulaması önce sunucuda, sonra istemcide uygulanır. Nesne sahibinin kimliği, sürüm, durum ve girdi özeti kontrol edilir. Sayfa kaldırılırken istek iptal edilir. Seçiciler, doğrulanmış tek envanter içinden çalışır.

Kayıtlı aşılma tanımları semantik tabloda yer alır. Donmuş sözleşme eşik–aşılma çiftleri için veri dizisi içermez. API’ye kayıtlı geçerli senaryo varsa EQ-8C/D grafik bileşeni aynı GMM, Mw, uzaklık ölçütü ve Vs30 içindeki kayıtlı medyan PGA noktalarını çizer. Diğer senaryolar tablo ve uygulanabilirlik durumuyla izlenir. AOI koordinat şeması API’deki gerçek sınır kutusunu kullanır.
