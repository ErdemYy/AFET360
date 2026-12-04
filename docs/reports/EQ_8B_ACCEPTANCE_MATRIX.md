# EQ-8B kabul matrisi

2 Aralık 2026 · **ACCEPTED / CLOSED — DOCUMENTED_LIMITATIONS**. Kullanıcı görsel teslimi ve belgelenen pilot/katalog sınırlarını kabul etti.

| # | Ölçüt | Sonuç | Kanıt |
| --- | --- | --- | --- |
| 1 | EQ-8A kapanışı | PASS | Kullanıcı kabulü, Full 19/19 |
| 2 | EQ-8A Review CI | PASS | 46af47e · 46742065120 |
| 3 | Eski sır bulguları | PASS | Tam fingerprint, kaynak satırı SHA-256 |
| 4 | Worktree izolasyonu | PASS | HEAD ve 65 eski PNG kontrolü |
| 5 | Backend freeze | PASS | Bilimsel dosya, migration ve OpenAPI diff'i boş |
| 6 | Ana Harita tutarlılığı | PASS | Ortak MapLibre ve kamera kontrolleri |
| 7 | EQ-8A tutarlılığı | PASS | Ortak başlık ve araştırma menüsü |
| 8 | Tema token'ları | PASS | EQ-8A token'ları |
| 9 | Gerçek API | PASS | Salt okunur izole runtime |
| 10 | Snapshot | PASS | Seçim, Ege ve Muğla, eski isteğin iptali |
| 11 | 2B harita | PASS | Gerçek AOI, olay, fay ve vektör altlık |
| 12 | Gerçek 3B | PASS | İzole manifest `DISPLAY_READY`. Tarayıcı gerçek Terrarium PNG aldı ve Muğla pilotu için 3B çizimi kaydetti. [Kapanış incelemesi](EQ_8B_CLOSURE_REPORT.md) |
| 13 | AOI | PASS | API'den EPSG:4326 sınır kutusu |
| 14 | Kanonik olay | PASS | GeoJSON source ve circle layer |
| 15 | Büyüklük | PASS | Boyut ve bilinmeyen çeperi |
| 16 | Derinlik | PASS | Km grupları ve bilinmeyen |
| 17 | Görsel kümeler | PASS | MapLibre kümelendirme ve ayrı lejant |
| 18 | Aktif fay | PASS | GEM gerçek katman ve segment geometrisi |
| 19 | Katman yönetimi | PASS | Aç/kapat, opaklık ve mod |
| 20 | Atıf | PASS | Altlık ve GEM lisansı |
| 21 | Tarih | PASS | Frozen UTC filtreleri |
| 22 | Büyüklük filtresi | PASS | Frozen aralık ve boş istek sonucu |
| 23 | Derinlik filtresi | PASS | Yüklü sonuçta km ve null ayrımı |
| 24 | Sayfalama | PASS | 100 kayıt, kısmi ve toplam ayrımı |
| 25 | Histogram | PASS | Yüklenen ve filtrelenen gerçek UTC olayları |
| 26 | Oynatma | PASS | Kronolojik imleç, duraklatma, reset |
| 27 | Olay inceleyicisi | PASS | Doğrulanmış kanonik kimlik ve run |
| 28 | Sağlayıcılar | PASS | USGS/EMSC revizyonu ve ISC kısıtı |
| 29 | Fay yakınlığı | PASS | Salt okunur 2B gerçek API |
| 30 | Fay inceleyicisi | PASS | Segment ve geometri provenansı |
| 31 | Seçim ve kamera | PASS | MapLibre odak ve klavye listeleri |
| 32 | Genel Bakış bağlantısı | PASS | Seçili snapshot taşınır |
| 33 | Uyarılar | PASS | TR/EN capability uyarıları |
| 34 | ISC hakları | PASS | Local-only, cross-site kapalı, raw ISC dışarıda |
| 35 | Veri yokluğu | PASS | Yükleme, boş ve hata ayrılır |
| 36 | İki tema | PASS | Gerçek Edge görünümleri |
| 37 | TR/EN | PASS | Ortak dil tercihi ve locale formatı |
| 38 | Duyarlı düzen | PASS | 320–1920 px yatay taşma kontrolü |
| 39 | Erişilebilirlik | PARTIAL | Klavye ve Escape test edildi. Fiziksel cihaz, tam ekran okuyucu denetimi yapılmadı. |
| 40 | Azaltılmış hareket | PASS | Oynatma kapalı, manuel aralık |
| 41 | Gerçek browser QA | PASS | İzole arşivle Atlas ve Genel Bakış |
| 42 | Ekran görüntüsü | PASS | Yeni QA dizininde masaüstü, tablet, mobil, olay/fay, hata |
| 43 | Performans | PASS | Yerel ilk veri ve WebGL, API oranları |
| 44 | Build ve TS | PASS | Üretim derlemesi ve strict TypeScript |
| 45 | Regresyon | PASS | Birleşik Full ve ayrı arşiv Playwright |
| 46 | Güvenlik | PASS | Gitleaks, JS/Python audit, Actionlint |
| 47 | Graphify | PASS | Ortak graf artımı ve manifest |
| 48 | Atlas Review CI | PASS | İnceleme teslimi `bf90d8c` · [46877829351](https://github.com/ErdemYy/AFET360/actions/runs/46877829351). Önceki uygulama `2664417` · [46876580830](https://github.com/ErdemYy/AFET360/actions/runs/46876580830). |
| 49 | EQ-8C | PASS | NOT_STARTED |
| 50 | Main merge | PASS | Draft PR üzerinden incelenir |

[EQ-8B teslimi](EQ_8B_REPORT.md) · [EQ-8A kapanışı](EQ_8A_CLOSURE_REPORT.md)
