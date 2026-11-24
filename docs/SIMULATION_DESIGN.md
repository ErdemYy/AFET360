# Simülasyon tasarımı

Tüm simülasyonlar [Scenario ve SimulationRun](DATA_CONTRACTS.md) üzerinden yürür. Parametreler, kapsam, varsayımlar, seed, native grid, model ve girdi sürümü sabittir. API işi kuyruğa verir. İptal, süre/bellek limiti ve atomik çıktı başarısız işin haritaya düşmesini engeller. Harita koşullu sonucu, geçerlilik alanını ve belirsizlik bandını gösterir.

| Senaryo | Tasarım ve girdi | Çıktı ve doğrulama |
| --- | --- | --- |
| Yangın (5) | DEM, doğrulanmış yakıt, rüzgâr, nem ve başlangıç çevresiyle NumPy/SciPy yayılım. Hücresel otomat deneysel aday, Rothermel yüzey yayılımı fiziksel baseline adayıdır. Yakıt, eğim ve rüzgâr parametrelerinin geçerlilik alanı belgelenir. [Orijinal model](https://research.fs.usda.gov/treesearch/32533) | Varış zamanı, koşullu çevre ve ensemble yayılım sınırı. Sentetik düz arazi/rüzgâr kontrolleri, bağımsız geçmiş yangın çevresiyle IoU ve zaman hatası. |
| Nehir ve şehir seli (6) | GloFAS debisi, DEM ve havza. Şehir seli için ayrı yüksek çözünürlüklü yüzey/drenaj ve yağış. Hidrolik sınır verisi yoksa su derinliği yayımlanmaz. | Su alanı ve derinlik yalnız yeterli modelle. Uydu/ölçümle olay bazında alan uyumu ve derinlik hatası. |
| Deprem (7) | Kullanıcı kaynak parametreleri, zemin vekili ve bölgesel GMPE. Büyüklük ve mesafe aralığı önceden doğrulanır. | PGA veya uygun şiddet katmanı, model belirsizliği ve nüfus kesişimi. Ölçülmüş yer hareketiyle karşılaştırma. [USGS model seçimi](https://ghsc.code-pages.usgs.gov/esi/shakemap/docs2020/manual4_0/tg_select.html) |
| Zincirleme (9) | NetworkX DAG, zaman sıralaması ve her kenarda ilişki türü, kanıt, kapsam ve varsayımlar. Monte Carlo yalnız tanımlı ve gerekçeli dağılımla. | Koşullu senaryolar, destek düzeyi ve duyarlılık. Döngü, zaman uyumsuzluğu, kanıtsız kesin iddia engellenir. |

Maruziyet hesapları birim ve nüfus raster yılına göre yapılır. NoData alanı, alan oranlarıyla bölünen nüfus varsayımı ve çift sayım kontrolü raporlanır. Çalıştırma büyüklüğü ve eşzamanlılık CPU bütçesine tabidir. [Bilimsel sınırlar](SCIENTIFIC_BOUNDARIES.md)
