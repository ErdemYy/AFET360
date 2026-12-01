# EQ-8A deprem araştırma arayüzü teslimi

1 Aralık 2026 · **REVIEW_REQUIRED** · Görsel kabul kullanıcıya ait.

## İnceleme

- Genel Bakış [127.0.0.1:3019/earthquake](http://127.0.0.1:3019/earthquake)
- Kaynak Merkezi [127.0.0.1:3019/earthquake#sources](http://127.0.0.1:3019/earthquake#sources)
- FastAPI [127.0.0.1:18087 sağlık](http://127.0.0.1:18087/health/ready)
- Yerel inceleme dalı `antigravity/earthquake-eq0-foundation`. İnceleme commit'i bu raporu içeren EQ-8A commit'idir. Draft PR #7 başlangıç başı `0ad7dd10d52866acf09bddf8c080e9d808497d3d` olarak doğrulandı. EQ-8A Review CI ve main merge **NOT_RUN**. Push için açık onay bekleniyor. [Draft PR #7](https://github.com/ErdemYy/AFET360/pull/7) · [Backend freeze CI](https://github.com/ErdemYy/AFET360/actions/runs/46162614248)

## İzolasyon ve arşiv

Başlangıç Git çalışma ağacı temizdi. Backend kaynakları, API sözleşmesi, bilimsel algoritmalar, migration, Python kilidi ve runtime script'leri freeze commit'iyle aynı Git içeriğinde. Diğer çalışma ağaçlarının HEAD'leri başlangıç ve sonda eşleşti. Wildfire, WildfireML ve CloudAcquisition kapsamındaki operasyonlar, PR'lar ve veri servisleri üzerinde işlem yapılmadı. Wildfire Phase 4A PAUSED/REVIEW_REQUIRED, WF-4B/4C/4D-PREP ACCEPTED/CLOSED, Cloud Real Pilot BLOCKED_AUTH/DEFERRED. Otomatik dış toplama DISABLED. Bu oturumda wildfire eğitimi, negatif etiket ve araştırma tahmini sıfır.

İzole PostGIS `afet360-eq-runtime-postgis`, `127.0.0.1:55439` üzerinde. Arşivler yalnızca mevcut yerel dosyalardan `earthquake_runtime.py import` ile yüklendi. Süre 234,83 sn, DB 213,12 MiB. API salt okunur hesapla loopback'te çalışıyor. `/health/ready` ve `/capabilities` HTTP 200 döndürdü. Bu oturumda ikinci tam arşiv import tekrarı ve 63 uç noktanın tamamı için EQ-7R doğrulama paketi yeniden çalıştırılmadı.

| Snapshot | Canlı API kanonik üyeliği |
| --- | ---: |
| `eq4-mugla-offshore-lowmag-v2` | 48.934 |
| `eq4-mugla-offshore-lowmag-v1` | 43.872 |
| `eq2-aegean-v1` | 11.026 |

Her sayı seçili snapshot üyeliğini gösterir. Tarihler, AOI edinim kesimi ve büyüklük bilgileri ayrı etiketlidir. Donmuş API kapsamı seçili analiz kohortu ve AOI edinim arşivi olarak ayrı verir. Tam kanonik olay-oluşum dönemi ve snapshot'a özgü edinim kesimi için yeni donmuş sözleşme alanları gerekir.

## Görsel kararlar ve bilimsel kapsam

Mevcut AFET360 marka işareti ve font dizisi, koyu/açık token'lar, kısa odak ve hover geçişleri, ana katalog ve bilimsel bağlam alanı kullanıldı. Tablet ve mobilde bilimsel bağlam kataloğun altına yerleşir. Grafik, API'nin EPSG:4326 sınır kutusunu coğrafi eksenlerle gösteren hafif bir koordinat şemasıdır. Basemap, olay katmanları ve 3B arazi EQ-8B kapsamındadır.

Genel Bakış, 23 gruplu bilimsel yetenek, dört engel dahil 9 kaynak kapısı, yerel provenans ve seçili kohort Mc sonuçları açılır. Katalog üyeliği, yöntem durumu, sansür ve belirsizlik gerçek API'den gelir. API'nin iki dildeki uyarıları, ISC gecikmesi ve `PUBLIC_SERVING_FAIL_CLOSED_REQUIRED` politikası görünür. Açık sekme içinde eski veri gösterilirse arayüz bunu bildirir.

Bu aşamada bilimsel model doğrulaması tekrarlanmadı. Bilimsel iletişim doğrulaması, API bayrakları ve donmuş yöntem sonuçlarının doğru yansıtılmasıyla sınırlı. Yeni saha çalışması, tahmin veya bilimsel kabul yok. [Bilimsel sınırlar](../earthquake/EARTHQUAKE_FRONTEND_SCIENTIFIC_UX.md) · [EQ-7R bilimsel inceleme](../earthquake/EARTHQUAKE_SCIENTIFIC_FINAL_REVIEW.md)

Makine sözleşmesiyle doğrulanan uçlar `capabilities`, `status`, `aois`, `historical/readiness`, `historical/snapshots`, `providers/readiness`, `faults/readiness`, `hazard/readiness`, `reconciliation/runs`, `analytics/runs` ve `analytics/completeness`. [Endpoint ve alan eşleştirmeleri](../earthquake/EARTHQUAKE_FRONTEND_API_INTEGRATION.md) · [Tasarım sistemi](../earthquake/EARTHQUAKE_FRONTEND_DESIGN_SYSTEM.md) · [Bilgi mimarisi](../earthquake/EARTHQUAKE_FRONTEND_INFORMATION_ARCHITECTURE.md)

## Tarayıcı kanıtı

Microsoft Edge, Node 24 ve yerel Next.js üretim derlemesi. Ekranlar iki tema ve iki dilde kontrol edildi. Aşağıdaki yerel yollar bu çalışma ağacının köküne göredir.

| Boyut | Tema / dil | PNG |
| --- | --- | --- |
| 1920 × 1080 | Koyu / TR | `.local/eq8a-qa-final/overview-1920-tr-dark.png` |
| 1440 × 900 | Koyu / TR | `.local/eq8a-qa-final/overview-1440-tr-dark.png` |
| 1280 × 800 | Açık / EN | `.local/eq8a-qa-final/overview-1280-en-light.png` |
| 768 × 1024 | Açık / TR | `.local/eq8a-qa-final/overview-768-tr-light.png` |
| 390 × 844 | Koyu / EN | `.local/eq8a-qa-final/overview-390-en-dark.png` |
| 1440 × 900 | Kaynak merkezi, koyu / TR | `.local/eq8a-qa-final/sources-1440-tr-dark.png` |

Beş boyutta yatay taşma testi geçti. Sınanan 13 metin/zemin çifti iki temada en az 4,5:1 verdi. Klavye ile içeriğe atlama, kaynak açıklaması, odak ve seçicinin erişilebilir adı kontrol edildi. Azaltılmış hareket altında geçiş süresi 0 sn. Açılabilir alanlar yerel HTML `details` öğeleriyle çalışır. Bu ekranda modal bulunmadığından modal odak tuzağı ve Escape testi uygulanamaz. Tam ekran okuyucu veya bağımsız WCAG denetimi **NOT_RUN**. Canlı Playwright akışında tarayıcı konsolu, beklenmeyen HTTP hatası ve dış origin isteği sıfırdı.

Üretim ölçümü tek yerel makinede. 20 ısınmış, sıralı özet isteği p50 112 ms, p95 131 ms. Sıkıştırma öncesi JSON 18.324 bayt. Bir 1440 px tarayıcı yüklemesinde FCP 964 ms, katalog hazır 1.287 ms, gözlenen etkileşimsiz yerleşim kayması toplamı 0,0134. Bu değerler geniş saha ölçümü kapsamına girmez. [Kabul matrisi](EQ_8A_ACCEPTANCE_MATRIX.md)

## Kalite kapıları ve güvenlik

| Kontrol | Sonuç |
| --- | --- |
| Git diff, freeze, TypeScript, ESLint ve üretim build | PASS |
| Ruff lint/format, mypy, uv lock, bilimsel TypeScript | PASS |
| Vitest | 16 PASS, yeni sözleşme testleri dahil |
| Playwright, mevcut fixture platformu | 3 PASS |
| Playwright, gerçek EQ-7R | 2 PASS |
| Playwright, ağ/yanıt fixture'ları | 2 PASS |
| Backend Pytest, bağımsız izole PostGIS | 261 PASS, Windows Selector döngüsüyle |
| İzole operasyon ve migration drift | PASS |
| Yedek/geri yükleme | Ayrı Compose proje adıyla fixture PASS. Genel tarihsel arşiv kurtarma NOT_RUN. |
| Bilimsel schema üretimi | Ham Windows kontrolü CRLF nedeniyle FAIL. Git freeze nesneleriyle yeniden üretilen JSON ve TS byte düzeyinde eşit. |
| pnpm audit ve uv audit | Her iki kilit için 0 açık. ESLint zincirindeki `cross-spawn` 7.0.6 → 7.1.2, doğrudan paket eklenmedi. |
| Gitleaks | EQ-8A dosya kapsamı temiz. Depo genelinde önceki wildfire ref geçmişinde 3 `generic-api-key` eşleşmesi nedeniyle FAIL. |
| Actionlint | Full koşusunda ve sabit 1.7.11 yerel araçla PASS. İlk Security koşusundaki araç indirmesi BLOCKED. |
| EQ-8A Review CI | NOT_RUN |

Birleşik Full koşusu 15 PASS, 3 FAIL, 1 BLOCKED verdi. Beş mevcut EQ entegrasyon testi Windows varsayılan event loop ile 503 verdi. Ayrı Selector koşusu 261/261 geçti. Fixture kurtarma, Full koşusunun varsayılan Compose adı yerine izole test proje adıyla yeniden çalıştırıldı. Full Gitleaks araç indirmesi engellendi. Ayrı tarama wildfire geçmişinde üç eşleşme raporladı. [cross-spawn güvenlik kaydı](https://github.com/advisories/GHSA-ghv9-86vm-4v8m)

## Graphify

Tek ortak graf yerel AST artımı ile yenilendi. İlk artım, JS/TS çözümleme girdi değişiklikleri nedeniyle kod grafını yeniden birleştirdi ve AST önbelleğinin %82'sini kullandı. Teknik Markdown bağlantıları doğrudan çıkarıldı. CSS ve OpenAPI dosyaları için gerçek import, belge bağlantısı ve sözleşme testi ilişkileri yerel olarak eklendi. 310 kapsam dosyasının hash'i doğrulandı. 2.642 düğüm, 7.135 kenar, 151 topluluk, 0 dangling edge, 0 harici giriş/çıkış token'ı. SQL AST ayrıştırıcı bu kurulumda eksik. Mevcut SQL kaynak sayıları kapsam doğrulaması sayılmaz. Graphify raporundaki Git başı artımın başladığı freeze commit'ini, kapsam manifesti ise teslimdeki kaynak içeriğini gösterir.

| Çıktı | SHA-256 |
| --- | --- |
| Kapsam manifestinin sıralı kaynak girdileri | `5c9d440f57d52d47ef86c2ff4a0bbbfdb2c4429e27bf6203c617fd6d1702f21e` |
| `graphify-out/manifest.json` | `d60f445d2d856cfafb5ada991a1686b3e0af169436c1ee23d8f644ccddd78b06` |
| `graphify-out/graph.json` | `18dfb728e9cf07485c1a82ac85bca38c5f1a6c9d658ff5a6ceb1a0ccbc6d874d` |

`.env`, ham arşivler, QA ekranları, yerel runtime verisi, DB dump, bağımlılıklar ve üretim çıktıları graf girdilerinin dışında tutuldu.

## Çalıştırma ve manuel kabul

Yerel frontend üretim derlemesinden açık bırakıldı. Yeniden başlatmak için PowerShell'de bu çalışma ağacının kökünden aşağıdaki adımları uygulayın.

```powershell
$py = (Resolve-Path ../AFET360/.venv/Scripts/python.exe).Path
& $py -B scripts/earthquake_runtime.py status
& $py -B scripts/earthquake_runtime.py start
& $py -B scripts/earthquake_runtime.py import
& $py -B scripts/earthquake_runtime.py serve
```

`start` ve `import` temiz veya boş deprem DB'si içindir. `serve` ayrı PowerShell'de bekler. Mevcut üretim derlemesini başlatmak için `apps/web` dizininden çalıştırın.

```powershell
$env:AFET360_EARTHQUAKE_API_URL = 'http://127.0.0.1:18087'
$env:AFET360_QUALITY_BUILD = '1'
pnpm exec next start --hostname 127.0.0.1 --port 3019
```

Ön plandaki iki sunucu Ctrl+C ile durur. Arka plandaki mevcut oturumu durdururken yalnızca `3019` ve `18087` loopback portlarını dinleyen EQ-8A Node/Python işlemlerini doğrulayıp kapatın. Sonra deprem DB'si için kökten `& $py -B scripts/earthquake_runtime.py stop` çalıştırın. Bu son komut izole konteyneri kaldırır ve sonraki açılış yeniden import gerektirir.

Manuel kabul için üç snapshot arasında geçiş yapın, Muğla v2'ye dönün, kaynak merkezinde AFAD ve ISC açıklamalarını açın. TR ve EN'de iki temayı, mobil genişliği ve bilimsel uyarıları inceleyin. EQ-8B ayrı onay gerektirir. [Atlas fizibilitesi](../earthquake/EQ_8B_FEASIBILITY.md)
