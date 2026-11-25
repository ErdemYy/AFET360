# Phase 3B-R görsel revizyon ve inceleme

25 Kasım 2026 · **REVIEW_REQUIRED** · [Yerel çalışma alanı](http://127.0.0.1:3000/) · [Taslak PR #3](https://github.com/ErdemYy/AFET360/pull/3)

Başlangıç `1d0efb183d4c06114180a0bb1b4ca3d27a037c1f`. Revizyon aynı `codex/phase-3b-professional-map` dalında. Son commit ve ona eşleşen CI sonucu [PR kontrollerinde](https://github.com/ErdemYy/AFET360/pull/3/checks) ve [yerel inceleme kaydında](../../.local/phase-3b/revision-1/REVIEW_RECORD.md) yer alır. Phase 3A CLOSED. Phase 3C ve Phase 4 NOT_STARTED.

## Tablet ve mobil

Orijinal 22 Chromium görüntüsü incelendi. Eski 768 × 1024 görüntüsünde yatay menü, logo ve sağ kontroller aynı alanı kullanıyordu. Eski tablet PASS kaydı yeniden değerlendirildi. 1120 px ve altında menü ikinci satıra alınır. 700 px ve altında altı modül üç sütun ve iki satıra yerleşir. [Eski tablet kanıtı](../../.local/phase-3b/screenshots/20_Tablet.png) · [Yeni tablet, koyu](../../.local/phase-3b/revision-1/screenshots/11_Tablet_768_Dark.png) · [Yeni tablet, açık](../../.local/phase-3b/revision-1/screenshots/11_Tablet_768_Light.png) · [Kabul matrisi](PHASE_3B_ACCEPTANCE_MATRIX.md)

Yedi ekran boyutunda, TR ve EN için 14 kombinasyonda logo, menü ve araçların DOM sınırları ve menü yazılarının kendi linklerine sığması ölçüldü. Görünür yazıların orta noktası tarayıcı hit testinde kendi bağlantısına düştü. 768 px örneğinde logo 49 px'de biterken menü 58 px'de başladı, araçlar 46 px'de bitti. Mobilde Veri Kalitesi ve Veri Kaynakları dahil tüm modüller açıldı. [DOM ölçümleri ve tarayıcı kanıtı](../qa/phase-3b/revision-1/browser-summary.json)

## Görsel ve işlevsel değişiklikler

- Panel satırları 13 px, başlıklar 16 px, bilgi satırı metadata'sı 12 px, masaüstü menüsü 13 px. Mobil menü 12 px. Teknik kimlikler kısaltıldı, tam değer başlık ipucunda ve kimlik kopyalama kontrolünde bulunur.
- OpenFreeMap vektör stilinde idari çizgilerin opaklığı azaltıldı ve yer adlarının kontrastı ayarlandı. Grid dolgusu normal durumda saydam, seçimde ince çift çerçeve kullanılıyor. Nötr altlık gerçek geometrilerle yeniden doğrulandı. [Altlık koşulları](../MAP_BASEMAP_LICENSES.md)
- Yoğun VIIRS noktalarında ekran konumuna göre erişilebilir kayıt seçicisi kullanılıyor. Gerçek kayıtta örnek tıklama 58 benzersiz kimlik verdi ve Enter ile seçilen kimlik ayrıntıya taşındı. Tam gözlem listesi üzerinden 138 kayıt erişilebilir. FRP, güven sınıfı ve edinim zamanı ayrıntıda.
- Meteoroloji grafiği birimli Y değerleri, UTC tarih-saat etiketleri, min/maks, imleçle ve klavyeyle saat seçimi, saklanan tahmin ufku ve edinim güncelliği sunuyor. Seçilen sıcaklık değeri API yanıtıyla eşleşti. Eksik saatlerin üzerinden çizgi geçmez. Tarihsel meteoroloji mevcut API'nin konum ve manifest kapsamını kullanıyor.
- Veri Kalitesi ekranı AOI, grid tanımları, seçili grid hücreleri, ilişkiler ve gözlem kapsamını özetliyor. Tahmin ve arşiv örneklemesi ayrı çubuklarda. Canlı tahmin için 10 km gridde 3/229 ve 5 km gridde 3/813 görüldü. Edinim ve manifest detayları erişilebilir.
- Veri Kaynakları 19 sağlayıcıyı gösteriyor. Arama ve üç durum filtresi kesişimli çalışıyor. Tablo başlığı sabit, sağlayıcı ayrıntıları açılabilir. `operational.provider_status` içindeki Open-Meteo sürümü `2B.1` olduğu halde readiness yalnız FIRMS ve USGS için sürümü değerlendiriyordu. Open-Meteo aynı kurala eklendi ve izole test `NOT_CONFIGURED` önceliğini doğruladı. Erişim, adaptör, lisans ve otomatik toplama ayrı durumlar. AFAD lisans incelemesi sürüyor.
- UTC şeridi, zaman ekseni izlenimi veren eşit aralıklı çubuklar yerine açılır kaynak özeti gösteriyor. VIIRS gözlem, meteoroloji geçerlilik, USGS olay zamanı ayrı adlandırılır. Mobilde açılan zaman özeti atıf alanının dışında kalır.

## Test ve veri bütünlüğü

Yerel Full 19/19. 183 Pytest, 9 Vitest, 2 izole Playwright. Son mobil zaman görünümü ve odak değişiminden sonra frontend lint, TypeScript, Vitest, production build ve Playwright tekrar geçti. Gerçek Edge Chromium akışı ayrı çalıştı, normal kullanımda sıfır konsol hatası. Tam WCAG denetimi, fiziksel mobil cihaz testi ve bağımsız bilimsel model geçerlemesi çalıştırılmadı.

Önce/sonra 32 bütünlük girdisi eşleşti. İlk 22 görüntünün dosya hash'leri ve iki kaynak PNG hash'i doğrulandı. 229/813 hücre, 288 ilişki, 138 VIIRS kaydı, hava ve USGS verisi korundu. Kapsam UNKNOWN, as-of false, otomatik toplama kapalı. Altyapı, API, web, worker ve scheduler çalışır. Graphify yerel artımlı güncellendi. [Kalite özeti](../qa/phase-3b/revision-1/quality.json) · [Görsel manifest](../qa/phase-3b/revision-1/screenshots.json)

## Yeni ekran görüntüleri

- [01 Main Map Dark](../../.local/phase-3b/revision-1/screenshots/01_Main_Map_Dark.png)
- [01 Main Map Light](../../.local/phase-3b/revision-1/screenshots/01_Main_Map_Light.png)
- [03 FIRMS Dark](../../.local/phase-3b/revision-1/screenshots/03_FIRMS_Dark.png)
- [03 FIRMS Light](../../.local/phase-3b/revision-1/screenshots/03_FIRMS_Light.png)
- [05 Weather Dark](../../.local/phase-3b/revision-1/screenshots/05_Weather_Dark.png)
- [05 Weather Light](../../.local/phase-3b/revision-1/screenshots/05_Weather_Light.png)
- [07 Data Quality Dark](../../.local/phase-3b/revision-1/screenshots/07_Data_Quality_Dark.png)
- [07 Data Quality Light](../../.local/phase-3b/revision-1/screenshots/07_Data_Quality_Light.png)
- [09 Data Sources Dark](../../.local/phase-3b/revision-1/screenshots/09_Data_Sources_Dark.png)
- [09 Data Sources Light](../../.local/phase-3b/revision-1/screenshots/09_Data_Sources_Light.png)
- [11 Tablet 768 Dark](../../.local/phase-3b/revision-1/screenshots/11_Tablet_768_Dark.png)
- [11 Tablet 768 Light](../../.local/phase-3b/revision-1/screenshots/11_Tablet_768_Light.png)
- [13 Mobile 390 Dark](../../.local/phase-3b/revision-1/screenshots/13_Mobile_390_Dark.png)
- [13 Mobile 390 Light](../../.local/phase-3b/revision-1/screenshots/13_Mobile_390_Light.png)
- [15 Desktop 1366](../../.local/phase-3b/revision-1/screenshots/15_Desktop_1366.png)
- [16 Compact 1024](../../.local/phase-3b/revision-1/screenshots/16_Compact_1024.png)
- [17 Overlapping Detections](../../.local/phase-3b/revision-1/screenshots/17_Overlapping_Detections.png)
- [18 Timeline UTC](../../.local/phase-3b/revision-1/screenshots/18_Timeline_UTC.png)
- [19 Basemap Fallback](../../.local/phase-3b/revision-1/screenshots/19_Basemap_Fallback.png)
- [20 Detection Selected](../../.local/phase-3b/revision-1/screenshots/20_Detection_Selected.png)
- [21 Mobile Source Times](../../.local/phase-3b/revision-1/screenshots/21_Mobile_Source_Times.png)
