# INTEGRATION-02 · Birleşik araştırma arayüzü

28 Aralık 2026 · REVIEW_REQUIRED_WITH_LIMITATIONS · [Taslak PR #67](https://github.com/ErdemYy/AFET360/pull/67)

[PR #66](https://github.com/ErdemYy/AFET360/pull/66) tabanı `1f174e4bf719a13de6974aa699eda1791ec2a6c7`. Ayrı worktree ve `codex/integration-02-multihazard-frontend` dalı kullanıldı. Main veya afet backend dalları birleştirilmedi. API, bilimsel motor, migration, veri, bağımlılıklar ve Wildfire edinimi değişmedi.

## Birleşik uygulamanın görsel kabulü

Proje sahibi 28 Aralık 2026 tarihinde [PR #67](https://github.com/ErdemYy/AFET360/pull/67) üzerindeki birleşik arayüzü görsel olarak kabul etti (**USER_VISUAL_ACCEPTED**). Görsel kabul HEAD’i `468746b89e12e06c48a39b3094c77d0cf441e18a`. Aynı SHA için [Full CI 52335665976](https://github.com/ErdemYy/AFET360/actions/runs/52335665976) **SUCCESS**, 19/19 kalite kontrolü geçti. Playwright sonuçları 23 geçti, 33 atlandı.

Kabul Türkiye ana haritasını, 81 il referansını, ortak navigasyonu, yedi modülü ve 68 afet ekranının mevcut tasarımını kapsar. Bilimsel ve teknik durum **REVIEW_REQUIRED_WITH_LIMITATIONS** olarak kalır. Görsel sürüm ile sonraki backend regresyonunun kanıtları [kabul matrisinde](INTEGRATION_02_ACCEPTANCE_MATRIX.md) ayrı izlenir.

## Teknik taban güncellemesi

Teknik doğrulama için [PR #66](https://github.com/ErdemYy/AFET360/pull/66) INTEGRATION-01R sürümü `689ed627308e4c00b08adb4fc1473e735ed15ef9` kullanıldı. [Full CI 52337786134](https://github.com/ErdemYy/AFET360/actions/runs/52337786134) aynı SHA üzerinde SUCCESS, 19/19 PASS. Birleşik regresyon commit’i `4a95769c0c9199e17a87aa5bee4184306eaeaf62`.

Yalnızca #66 tabanı birleştirildi. Durum ve devir belgelerinin sonuna eklenen iki ayrı kayıt korundu. Git ağaç karşılaştırmasında `apps/web` görsel sürümle birebir aynı (`a3e72f452bf0a78e9b3dc917ac09e6a6327f069d`). `apps/api` ve `infrastructure` dizinleri #66 ile birebir aynı. Bu kabul güncellemesinde yeni uygulama kodu, migration veya kalıcı veri aktarımı yapılmadı. Görsel referans değişmedi.

## Kabul ve kaynak denetimi

Her PR'ın GitHub HEAD'i yerel nesneyle karşılaştırıldı. Kabul edilen sürümün PR HEAD'inin atası olduğu ve arada `apps/web` farkı bulunmadığı doğrulandı. Son sütun PR tabanından üç noktalı farktaki web dosyası sayısını ve bunlardan modüle özgü alınanları verir. Ortak ata #66 başlangıç commitine göredir. Hiçbir frontend HEAD'i #66'nın atası değildir.

| Kaynak | Görsel sürüm | Kabul kaydı | PR HEAD | Ortak ata | Web / özel |
|---|---|---|---|---|---|
| [#7](https://github.com/ErdemYy/AFET360/pull/7) earthquake | `ff516d867409d44365eb85955f3b501ef8457ba3` | `4e5b3f9285b53af48f520ff968fc67b5c1b7b2b8` | `0b73b711016fd99483de24836abb0ea8c3161784` | `01c7b99b243de47cac9e4471cf4b19e30781a492` | 65 / 61 |
| [#13](https://github.com/ErdemYy/AFET360/pull/13) flood | `8cdc22f486ab1c16030df7d30ae4a1216e8f4902` | `77f5d85378033de4301f37698abc9d542a2d1814` | `77f5d85378033de4301f37698abc9d542a2d1814` | `50812c04f293e6b862079ba69ef474ba50867d33` | 30 / 25 |
| [#25](https://github.com/ErdemYy/AFET360/pull/25) landslide | `07c6f768015fbd85e3f1678522f093a440659709` | `e5b079a640feb6311c76dfbcde05b865a3ee0aa5` | `e5b079a640feb6311c76dfbcde05b865a3ee0aa5` | `44bc0b6d0055cd35a8713452a38b8845cdcc333e` | 34 / 29 |
| [#30](https://github.com/ErdemYy/AFET360/pull/30) meteorology | `c3b22db7fc424b18954697021dc8a388fdcbd482` | `6abc1ff624cb47ed8703390b6c58eb9ce49d541c` | `6abc1ff624cb47ed8703390b6c58eb9ce49d541c` | `b5f2bc5c16f2e8b77c45d437ee0ecdcc814ecd5b` | 20 / 17 |
| [#44](https://github.com/ErdemYy/AFET360/pull/44) drought | `bc3edd54e2915ad757201b6be1c660c1644a6cc1` | `4f0e07e1eca85524a52d1848d615c259f0baad20` | `4f0e07e1eca85524a52d1848d615c259f0baad20` | `6c1da32158be8e572ec5b27b49e1dfc577dc53ec` | 21 / 18 |
| [#54](https://github.com/ErdemYy/AFET360/pull/54) avalanche | `31e9232619c1bc6a1e78675549ba8ff7510dc16f` | `935a1ae834c5476d0b0285e826cc116ae1ae33c3` | `935a1ae834c5476d0b0285e826cc116ae1ae33c3` | `4167f9ebf00f963adbd51c4abee3fcfc800a15d9` | 18 / 15 |
| [#65](https://github.com/ErdemYy/AFET360/pull/65) tsunami | `67b4189d2370b94f895cd1f82040973b8478316b` | `111829318f43997e289269719bdc5a16e49ea6e4` | `111829318f43997e289269719bdc5a16e49ea6e4` | `87472a0062dd2a1c72e15136a45a03d18d8e2fb1` | 20 / 16 |

Deprem EQ-FI kapanışı ve EQ-9 dondurması ayrı kayıtlardır. Diğer altı modülün görsel kabulü kaynak PR'larla sınırlıdır. Kaynak kanıtları ilgili commitlerdeki EQ_FI_CLOSURE_REPORT ve FL, LS, MET, DR, AV, TS FE-01 kabul matrisleri ile görsel QA raporlarıdır. Eski teslim belgeleri yeni kabul gibi kopyalanmadı.

## Uygulama

- Ana harita başlığındaki Afetler düğmesi, mevcut dialog bileşeninde yedi modüle erişim verir. Modül başlıkları, alt menüler, grafikler, tablolar ve filtreler korunur. Harita modları ve araştırma rotaları birlikte çalışır.
- Ortak MapLibre bileşeni deprem haritası yaşam döngüsünü, sınır odaklamayı, izinli yerel karoları ve Tsunami çizgi renklerini birleştirir. İl merkezleri ayrı referans katmanıdır. Gerçek katmanların tarihleri ve pilot kapsamları devralınır.
- Yalnız modüle özgü dosyalarda üç deprem proxy adresi, heyelan atlas sorgu sınırı ve beş giriş testi uyarlandı. Ortak tema ve dil tercih anahtarı korundu. Playwright süre sınırı genişleyen test kümesi için 120 saniyeden 480 saniyeye çıkarıldı. Test hata kayıtları yalnız dosya ve satır numarası içerir.
- Yerel önizleme [ana harita](http://127.0.0.1:3182/) ve [FastAPI](http://127.0.0.1:18082/health/ready). Sunucu için `AFET360_WEB_API_BASE_URL` tek kaynaktır. Deprem yerel erişim koruması `AFET360_EARTHQUAKE_LOCAL_RESEARCH=1` ile yalnız loopback ortamında etkinleştirildi. Kalite derlemesi `AFET360_QUALITY_BUILD=1` kullanır.

[Rotalar](INTEGRATION_02_ROUTE_PARITY_MATRIX.md) · [API](INTEGRATION_02_API_PARITY_REPORT.md) · [Görsel QA](INTEGRATION_02_VISUAL_QA_REPORT.md) · [Kabul](INTEGRATION_02_ACCEPTANCE_MATRIX.md) · [Sınırlar](INTEGRATION_02_LIMITATIONS_REGISTER.md)
