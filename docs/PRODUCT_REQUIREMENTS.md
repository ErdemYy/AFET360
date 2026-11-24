# Ürün gereksinimleri

| Alan | Fonksiyonel kapsam | Kabul gözlemi |
| --- | --- | --- |
| Orman yangını | FIRMS sıcak noktaları ve arşiv, meteoroloji, bitki örtüsü, toprak nemi, arazi ve FWI. 24/48/72 saat tehlike, tutuşma olasılığı, aktif tespit ve yayılım ayrı çıktı türleri. Tarihsel tekrar ve maruziyet. | Bir sıcak noktanın edinim zamanı ve sensörü görülebilir. Her ufkun veri yeterliliği bağımsız gösterilir. |
| Deprem | AFAD/USGS katalogları, büyüklük türü ve derinlik, aktif fay ve tehlike, senaryo sarsıntısı, nüfus, hastane, yol, toplanma alanı ve geçmiş tekrar. Araştırma amaçlı erken uyarı ayrı gelecek kapsamı. | Parametreleri ve GMPE geçerlilik aralığı görünen bir senaryo sorgulanır. |
| Sel | Yağış, nehir debisi, DEM, eğim, akış yönü ve toprak doygunluğu. Nehir taşkını ve ani şehir seli ayrı analiz. Su baskını, veri ve model yeterliliğine bağlı. | Debi öngörüsü ile su derinliği farklı katmanlarda gösterilir. |
| Heyelan | Eğim, jeoloji, yağış, toprak nemi, örtü değişimi ve olay envanteri. Duyarlılık ve yağış tetiklenmesi ayrı değerlendirilir. | Envanter kapsaması ve duyarlılık ölçeği görülebilir. |
| Meteoroloji | Aşırı sıcaklık, fırtına, şiddetli yağış, kuraklık ve tarımsal don. Çığ için veri ve alan modeli kapısı. | Eşik, zaman penceresi ve kaynak model sürümü gösterilir. |
| Zincirleme tehlike | Yangın sonrası örtü kaybı, yoğun yağış, erozyon, taşkın/heyelan. Deprem sonrası altyapı kesintisi ve ikincil etkiler. | Her ilişki türü ve kanıtı incelenebilir. |
| Platform | Kaynak denetimi, bölge takibi, rapor, araştırma bildirimi ve resmî uyarı. | Kullanıcı rolü ve kaynak verisinin erişim politikası sorguya ve dışa aktarıma uygulanır. |

## İlk çalışan MVP

**Pilot önerisi** Muğla il sınırı ve model/uydu ayak izi için belgelenmiş tampon. Bölge geometrisinin sürümü ve lisansı veri kabulünde sabitlenir. Ege'nin kıyı ve dağlık alanları farklı temsil hataları üretebilir. 2021 Ege yangınları tarihsel inceleme gerekçesi sağlar. Operasyon benzeri model testine ancak aynı tarihte erişilebilir tahmin arşivi varsa alınır. Pilot dışına performans genellenmez. [2021 Ege ve Akdeniz yangın analizi](https://www.tuba.gov.tr/en/publications/non-periodical-publications/science-and-thought-series-1/forest-fires-causes-effects-monitoring-precautions-and-rehabilitation-activities/temporal-analysis-of-forest-fires-with-remote-sensing-technologies-mediterranean-and-aegean-fires-in-2021)

- Phase 2–3 veri MVP'si NASA FIRMS VIIRS, Open-Meteo saatlik tahmin ve doğrulanmış pilot sınırını kapsar. Bir haritada sıcak nokta ve hava tahmini, iki ayrı kaynak zamanı ve legend ile açılır. Sağlayıcı hatası, boş sonuç ve eski veri durumları görülebilir.
- Phase 4 araştırma artımı 24/48/72 saat için tehlike endeksi veya uygun kanıt sağlandığında kalibre edilmiş tespit olasılığı ekler. EFFIS FWI karşılaştırma kaynağıdır. Arşiv veya etiket eşiği karşılanmazsa ilgili ufuk INSUFFICIENT_DATA döner. [Araştırma kabul kapısı](research/ACCEPTANCE_METRICS.md)
- MVP erişimi akademik, salt okunur pilot. Public bildirim, ulusal kapsam, yayılım ve diğer afet modelleri sonraki fazlardadır.

## Ortak gereksinimler

Her analizde kaynak, veri zamanı, model sürümü veya gerekçeli uygulanamazlık, geçerlilik, çözünürlük ve belirsizlik görünür. TR/EN, klavye ve renk körlüğü uyumu [ekran şartnamesinde](UI_UX_SPECIFICATION.md) tanımlanır. Rol, kaynak lisansı ve veri kalitesi [güvenlik](SECURITY_MODEL.md) ve [veri yönetişimi](DATA_GOVERNANCE.md) kapılarıdır.
