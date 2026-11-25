# Phase 3B görsel QA

Koyu ve açık referanslar bağımsız incelendi. Gerçek kullanıcı arayüzü Windows Edge Chromium üzerinden, yerel FastAPI ve OpenFreeMap ile görüntülendi. Kesinti örneğinde ağ engeli yalnız tile sağlayıcısı için uygulandı. Boş sonuç gerçek başka tarih aralığından geldi. [Referans çözümlemesi](../PHASE_3B_REFERENCE_ANALYSIS.md)

| Alan | Karşılaştırma |
| --- | --- |
| Yerleşim | Üst menü, iki panel, bağımsız zaman şeridi ve merkezde geniş harita korundu. Sağ panel açılışta bölge özeti, seçimde kayıt odaklı inceleme sunuyor. |
| Koyu tema | İlk ölçümde Fiord'un kara ve deniz tonları birbirine yakındı. İkinci palette lacivert deniz, düşük doygunluklu kara, okunur yer etiketi ve daha hafif AOI dolgusu seçildi. |
| Açık tema | Gri deniz yerine açık mavi, açık kara ve daha koyu grid çizgileri kullanıldı. Beyaz paneller ve mavi-gri ayırıcılar referans düzenini izliyor. |
| Bilimsel gösterim | Referanstaki risk halkasının yerinde gerçek kayıt mevcudiyeti halkası var. Ürün renkleri ve nokta türleri tutarlı. Meteoroloji gösterimi tek değişkene ve gerçek saatlik birime dayanıyor. |
| Tablet ve mobil | Paneller çekmeceye, sağ inceleme küçük ekranda alt panele dönüşüyor. Ölçek lejandın üzerine taşındı. Son sürümde çekmece açıkken OSM atfı ayrı şeritte kalıyor. |
| Farklar | Uydu kompozisyonu yerine doğrulanmış vektör harita kullanılıyor. Konum kartı kapsamı özetliyor. Gerçek veri günleri ve sayım çubukları, oynatma düğmelerinin yerini alıyor. |

## Ekran görüntüleri

01–16 1920 × 1080. 17–18 390 × 844. 19 1366 × 768. 20 768 × 1024. 21 1440 × 900. 22 1920 × 1080. 1440 × 900 ve 1280 × 800 normal görünümünün overflow ve atıf kontrolleri de çalıştırıldı.

- [01 Main Map Dark](../../.local/phase-3b/screenshots/01_Main_Map_Dark.png)
- [02 Main Map Light](../../.local/phase-3b/screenshots/02_Main_Map_Light.png)
- [03 Wildfire Dark](../../.local/phase-3b/screenshots/03_Wildfire_Dark.png)
- [04 Wildfire Light](../../.local/phase-3b/screenshots/04_Wildfire_Light.png)
- [05 Weather Dark](../../.local/phase-3b/screenshots/05_Weather_Dark.png)
- [06 Weather Light](../../.local/phase-3b/screenshots/06_Weather_Light.png)
- [07 Earthquake Dark](../../.local/phase-3b/screenshots/07_Earthquake_Dark.png)
- [08 Earthquake Light](../../.local/phase-3b/screenshots/08_Earthquake_Light.png)
- [09 Data Quality Dark](../../.local/phase-3b/screenshots/09_Data_Quality_Dark.png)
- [10 Data Quality Light](../../.local/phase-3b/screenshots/10_Data_Quality_Light.png)
- [11 Data Sources Dark](../../.local/phase-3b/screenshots/11_Data_Sources_Dark.png)
- [12 Data Sources Light](../../.local/phase-3b/screenshots/12_Data_Sources_Light.png)
- [13 Grid Inspector Dark](../../.local/phase-3b/screenshots/13_Grid_Inspector_Dark.png)
- [14 Grid Inspector Light](../../.local/phase-3b/screenshots/14_Grid_Inspector_Light.png)
- [15 Layers And Filters Dark](../../.local/phase-3b/screenshots/15_Layers_And_Filters_Dark.png)
- [16 Layers And Filters Light](../../.local/phase-3b/screenshots/16_Layers_And_Filters_Light.png)
- [17 Mobile Dark](../../.local/phase-3b/screenshots/17_Mobile_Dark.png)
- [18 Mobile Light](../../.local/phase-3b/screenshots/18_Mobile_Light.png)
- [19 Desktop 1366](../../.local/phase-3b/screenshots/19_Desktop_1366.png)
- [20 Tablet](../../.local/phase-3b/screenshots/20_Tablet.png)
- [21 Basemap Fallback](../../.local/phase-3b/screenshots/21_Basemap_Fallback.png)
- [22 Empty State](../../.local/phase-3b/screenshots/22_Empty_State.png)

Dosyalar yerel ve Git kapsamı dışındadır. [Boyut ve SHA-256 manifesti](../qa/phase-3b/screenshots.json)
