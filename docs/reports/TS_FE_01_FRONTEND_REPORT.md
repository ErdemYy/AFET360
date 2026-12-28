# TS-FE-01 · Ulusal tsunami araştırma alanı

28 Aralık 2026 · Görsel kabul `USER_VISUAL_ACCEPTED`. Bilimsel ve teknik durum `REVIEW_REQUIRED_WITH_LIMITATIONS`.

Proje sahibi PR #64 tabanındaki [PR #65](https://github.com/ErdemYy/AFET360/pull/65) için 12 ekranın tamamını görsel olarak onayladı. Kabul edilen sürüm `67b4189d2370b94f895cd1f82040973b8478316b`, [Full CI 52303405743](https://github.com/ErdemYy/AFET360/actions/runs/52303405743) 19/19 PASS.

Taban PR #64, `87472a0062dd2a1c72e15136a45a03d18d8e2fb1`. Hedef dal `antigravity/tsunami-ts9-final-backend-review`. Çalışma dalı `codex/tsunami-ts-fe-01-research-workspace`. Main birleştirmesi yok.

[Önizleme](http://127.0.0.1:3181/tsunami) · [Yerel OpenAPI](http://127.0.0.1:8181/openapi.json) · [Ekranlar](TS_FE_01_ACCEPTANCE_MATRIX.md) · [API](TS_FE_01_API_PARITY_MATRIX.md) · [Görsel QA](TS_FE_01_VISUAL_QA_REPORT.md) · [Tasarım uyumu](TS_FE_01_CROSS_HAZARD_DESIGN_PARITY_REPORT.md)

## Uygulama ve kanıt

- Ana haritadan açılan 12 ekran, ortak dil ve tema tercihleri, MapLibre, klavye erişimli kayıt seçimi ve bilimsel sınırlar. İstemci etkin görünüm ve katmanlar için istek yapar. 180 ms geciktirme, iptal, 15 sn vekil zaman aşımı, 60 sn süreli sınırlı bellek önbelleği ve elle yeniden deneme kullanır. Otomatik tekrar yok.
- İzole ve geçici PostGIS 17/3.6, `afet360_test_tsfe01`, yalnız yerel port 55481. TS9 denetimindeki başlangıç sürümüyle tsunami zinciri `ts_0010_ts8_verification` seviyesine yükseltildi. Mevcut TS1 ve TS2–8 içe aktarıcıları, 30/30 SHA-256 eşleşmesi, FastAPI uygulama rolü. Kalıcı kullanıcı veritabanına erişilmedi. Ana platformun diğer veri servisleri bu izole şemada eksik olabilir.
- 60/60 GET, 36 CONNECTED_POPULATED ve 24 CONNECTED_EMPTY. İstemci sözleşmesi OpenAPI parametrelerini, ortak yanıt yapısını ve gözlem alanlarını tiplendirir. Serbest metadata ve değişken kayıtlar alan bazında işlenir. Tüm alanlar için bağımsız çalışma zamanı şeması yok.
- Node 24.22.3 ile TypeScript, ESLint ve production build geçti. Vitest 4 dosya, 16 test geçti. Gerçek yerel önizlemede Playwright 2/2 geçti. 12 rota ve 60 sekme, OpenAPI parametreleri, ana harita bağlantısı, dil, tema, klavye, mobil kontroller ve sınır bayrakları denetlendi. Test içinde 422/503 kesintileri taklit edildi ve yeniden deneme sınandı. Ters bbox gerçek serviste 422 döndü.
- Bilimsel motor, backend API kaynağı, migration ve ham veri değişiklikleri ayrı ayrı 0. Graphify NOT_RUN. Bu çalışma ağacında doğrulanabilir graf ve kapsam bilgisi yok. Yerel Full, Integration ve Security ayrı çalıştırılmadı. Exact HEAD ve GitHub Full sonucunun kayıt yeri Draft PR kontrol geçmişidir.

## Bilimsel sınırlar ve sözleşme farkları

Yazılım kontrolleri fiziksel doğrulama sağlamaz. Yeni bilimsel doğrulama yapılmadı. Varış zamanı karşılaştırması yalnız üç uyumlu çiftle keşifseldir. Model eğitilmedi ve kalibre edilmedi. Tahmin, resmî uyarı ve doğrulanmış su basması öngörüsü kapalıdır.

Uç listesi belgelerle eşleşti. Bazı temel sözleşmeler TS0/TS1 planlama durumunu koruyor. Örneğin model hazırlığı katalogda bulunan batimetriyi henüz edinilmemiş olarak tarif ediyor. Coğrafya geçici sınıflandırma, kıyı özeti ise doğrulanmış kesişim sunuyor. Genel bakış sayıları bu nedenle ilgili envanter ve özet uçlarından okunur.

Tekil olaylar, kıyı gözlemleri, gözlem serileri, kıyı profilleri, dikey dönüşüm kayıtları, bültenler ve sinyal tekrarı boş. Yedi sınıf ve BCE/CE aralığı özetten gelir. Olay bazlı filtreler yalnız yüklenen veri sayfasında ve ayırt edici değer olduğunda sunulur. Kıyı DEM ve raster pikselleri, il poligonları, zaman adımlı dalga alanları ve sanal mareograf serisi yayımlanmıyor. Bu nedenle raster, taşkın alanı ve dalga animasyonu çizilmedi. Kapsam oranları yalnız sunulan metrik adlarıyla gösterilir. MSL, LAT ve EGM2008 ayrı kalır.

## Görsel kabul sonrasında açık kalan konular

- 36 dolu ve 24 boş yanıt korundu. Artifact aktarımı kısmi kaldığı için tekil tarihsel olaylar, run-up kayıtları, deniz seviyesi ölçümleri ve kıyı profilleri bu önizlemede boş. Sanal mareograf çıktıları yalnızca özet içeriyor.
- Dikey datum uzlaştırması tamamlanmadı. `INUNDATION_MODEL_BLOCKED_INPUTS` sürüyor. Keşifsel varış zamanı doğrulaması üç gözlem çiftiyle sınırlı.
- `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `CONTRACT_ONLY_NOT_ACTIVE` ve `official_tsunami_warning=false` korundu.
- Birleşik yedi modüllü tarayıcı testi, tam WCAG denetimi ve fiziksel cihaz doğrulaması yapılmadı. Görsel kabul yeni bir bilimsel doğrulama sağlamaz.
