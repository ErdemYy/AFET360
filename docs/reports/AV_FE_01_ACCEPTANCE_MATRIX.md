# AV-FE-01 · İnceleme matrisi

Proje sahibi 27 Aralık 2026 tarihinde PR #54 kapsamındaki 12 çığ araştırma ekranını görsel olarak onayladı (`USER_VISUAL_ACCEPTED`). Bilimsel ve teknik durum `REVIEW_REQUIRED_WITH_LIMITATIONS` olarak kaldı.

Görsel kabul HEAD’i `31e9232619c1bc6a1e78675549ba8ff7510dc16f` için [Full CI 52137436163](https://github.com/ErdemYy/AFET360/actions/runs/52137436163) 19/19 PASS ile tamamlandı.

Kısmi AV-4R aktarımı sonrasında yol parametresi gerektirmeyen 131 GET isteğinde 85 dolu ve 45 boş yanıt kaydedildi. `terrain/coverage` HTTP 503 döndürdü. Yedi detay isteğiyle toplam 138 GET sözleşmesi korundu. Geometri sunmayan katmanlar `METADATA_ONLY` olarak kalır. Bilimsel doğrulama eksikleri sürüyor. `MODEL_NOT_TRAINED`, `NOT_MODEL_READY` ve `NOT_CALIBRATED` durumları korunuyor.

| Rota | Kontrol | Sonuç ve sınır |
|---|---|---|
| /avalanche | Ana haritadan giriş, sekiz özet | Gerçek kayıt sayıları, boş tablolarda metin |
| /avalanche/atlas | MapLibre, bbox, iptal, sayfalama | 81 idari geometri, yedi yaklaşık konum, PRA geometrileri. İl bazlı arazi desteği gri ve turkuaz sınırlarla ayrılır. Piksel düzeyi raster yok. |
| /avalanche/history | Kanonik, ham, etki ve kanıt | Doğrulama durumları ayrı gruplar. Tarih hassasiyeti korunur. |
| /avalanche/terrain | DEM, eksik paftalar, türevler, örtü | Fiziksel destek %14,48 ile sınırlı. Raster METADATA_ONLY. terrain/coverage 503. |
| /avalanche/snowpack | ERA5-Land, ay, pilot, SWE, gözlem ve ıslak kar | Aylık karşılaştırma ve tablo. Zayıf katman veya stabilite sonucu yok. |
| /avalanche/release-areas | Seçili sayfada GeoJSON, senaryo ve pafta | İlk 20 geometri görüntülendi. Aday API’sinde AOI sansürü ve pilot kimliği yok. |
| /avalanche/triggers | Saatlik seri, pilot filtresi, dönem, bileşik | 26 bağlı hücre ve 6 saatlik seri ayrıldı. Eş zamanlılık aynı hücre ve saat üzerinden incelenebilir. |
| /avalanche/runout | Dört açı ayrı seçildi | Parametre sözlüğü var. Track, profil ve zarf kayıtları boş. Çizilebilir track ve zarf alanı yok. |
| /avalanche/exposure | Dört senaryo ve başlangıç grupları | İl özetleri dolu. Karşılaştırma ve varlık listeleri boş. Kategori dışındaki hassas ayrıntılar arayüzde gösterilmiyor. |
| /avalanche/verification | Etiket, protokol, sızıntı, baseline, belirsizlik, kalibrasyon | NULL değerler boş. Başarı grafiği yok. |
| /avalanche/sources | Kaynaklar, haklar, erişim ve revizyonlar | Yalnız varsayılan aktif kayıtlar. Eski sürüm karşılaştırması yok. |
| /avalanche/readiness | 6 ürün × 12 boyut ve 9 plan | Bileşik puan ve canlı servis yok. |

FE-01 ve FE-02 tasarım ve sözleşme kontrolleri [tasarım](AV_FE_01_CROSS_HAZARD_DESIGN_PARITY_REPORT.md) ve [API](AV_FE_01_API_PARITY_MATRIX.md) raporlarında. FE-03–05 için boş, NULL, 503 ve temel bayraklar test edildi. Bütün bilimsel durumların dolu örnekleri mevcut değil. FE-06 yerel sonuçları [QA raporunda](AV_FE_01_VISUAL_QA_REPORT.md). Tam CI sonucu PR’ın son commitindeki quality çalışmasından izlenir.
