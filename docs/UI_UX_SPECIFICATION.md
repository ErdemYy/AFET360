# Arayüz ve kullanıcı deneyimi

İş istasyonu odaklı, harita merkezli yerleşim. Katman listesi, zaman navigasyonu ve veri detay paneli ilgili sayfada görünür. NASA Earthdata, ArcGIS, Google Earth ve operasyon merkezlerinden bilgi hiyerarşisi ve arama davranışları referans alınır. Tipografi ölçüm ve birim okumayı kolaylaştırır. Dark/light için semantik token, TR/EN için locale dosyaları, her ölçekte legend bulunur.

| Sayfa | Kullanıcı amacı | Bileşen ve işlev | Veri bağımlılığı |
| --- | --- | --- | --- |
| Landing Page | Platformu ve pilotu anlamak | Amaç, kapsam, araştırma niteliği, çalışma alanına giriş | Statik proje ve durum bilgisi |
| Command Center | Bölge durumunu hızlı taramak | Harita, güncellik, katman ve olay seçimi | Pilot AOI, FIRMS, Open-Meteo |
| Interactive Earth | Alan ve katman keşfetmek | Harita, arama, projeksiyon/kapsam göstergesi. Globe isteğe bağlı | Basemap, vector/raster tiles |
| Risk Radar | Ufuk ve bölge kıyaslamak | Filtre, legend, kalite ve boş sonuç | HazardForecast, RiskAssessment |
| Wildfire Intelligence | Tespit ve tehlikeyi incelemek | Sıcak nokta detayları, FWI ve 24/48/72 saat seçici | FIRMS, NWP, EFFIS, model |
| Earthquake Intelligence | Katalog ve senaryo incelemek | Olay listesi, derinlik, büyüklük, fay ve sarsıntı katmanı | AFAD/USGS, MTA, GMPE |
| Flood Intelligence | Nehir ve şehir selini incelemek | Debi grafiği, alan/derinlik legend, havza seçimi | GloFAS, DEM, yağış ve sensör |
| Landslide Intelligence | Duyarlılığı incelemek | Eğim, jeoloji, envanter ve tetikleyici ayrımı | MTA, DEM, yağış/nem |
| Weather Intelligence | Meteorolojik koşulları incelemek | Zaman grafiği, model koşusu, eşik ve birimler | NWP, yetkili gözlem/uyarı |
| Cascading Hazards | Koşullu ilişkileri sorgulamak | Kanıt grafı, bağımlılık türü ve zaman | Sürümlü senaryo/kanıt |
| Historical Replay | Geçmiş olayın görünümünü oynatmak | Zaman çizelgesi, as-of seçimi ve veri boşluğu | Olay, kaynak revizyon ve iz |
| Simulation Studio | Senaryo tanımlamak | Parametre formu, job durumu, iptal ve sonuç farkı | Scenario, SimulationRun |
| Satellite Explorer | Sahne karşılaştırmak | AOI, sahne, tarih, bulut maske ve bant görünümü | CDSE, sahne metadata/tiles |
| Region Intelligence | Maruziyet incelemek | Bölge özeti, nüfus yılı ve kapsam | AOI, WorldPop, OSM |
| Alert Center | Yetkili uyarı ve araştırma bildirimlerini okumak | Ayrı kanallar, kaynak, geçerlilik ve okuma durumu | OfficialAlert, ResearchAdvisory |
| Model Laboratory | Deney ve metrik karşılaştırmak | Model kartı, ufuk tablosu, reliability ve manifest | ModelArtifact, evaluation |
| Data Sources | Güvenilirlik ve köken sorgulamak | Erişim, lisans, freshness ve manifest izi | DataSource, DataQuality |
| Reports | Kaynaklı sonuç dışa aktarmak | Bölge, analiz sürümü ve indirme durumu | Rapor ve yayın izinleri |
| Settings | Dil, tema ve bölge takibini yönetmek | Locale, tema, abonelik ve bildirim onayı | Kullanıcı ayarları, WatchRegion |

Phase 3'te Command Center'ın pilot akışı ve kaynak detayı, Phase 4'te yalnız bilimsel kapıyı geçen yangın çıktıları. Diğer sayfalar ilgili motor izin verince ve Phase 11'de ortak tasarımla genişler. Erişilebilirlik hedefi WCAG 2.2 AA. Klavye sırası ve odak, ekran okuyucu için harita dışı tablo, yakınlaştırma düğmeleri ve erişilebilir durum mesajları. Risk paletinde renk + sembol ve metin. Kritik katmanlarda renk körlüğü kontrolü. Loading, empty, error, stale ve partial durumları kaynak bazında ayrılır. Veri yoksa sahte katman veya işlevsiz kontroller oluşturulmaz. Görsel tasarım ölçüm odaklı, sade ve kontrollü. 3B yalnız veri gerektirirse. Referans görselleri sağlanınca `Design/References` altında tutulur. [WCAG](https://www.w3.org/TR/WCAG22/)
