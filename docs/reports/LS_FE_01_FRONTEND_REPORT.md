# LS-FE-01 Heyelan araştırma çalışma alanı

16 Aralık 2026 · **USER_VISUAL_ACCEPTED** · **REVIEW_REQUIRED_WITH_LIMITATIONS** · [Yerel önizleme](http://127.0.0.1:3018/landslide)

## Görsel kabul kaydı

Erdem, 16 Aralık 2026 tarihinde yerel Heyelan frontend’ini inceleyerek “Bu da tamamdır inceledim güzel.” beyanıyla görsel kabul verdi. Görsel durum **`USER_VISUAL_ACCEPTED`**. Bilimsel ve teknik durum **`REVIEW_REQUIRED_WITH_LIMITATIONS`**.

İncelenen [Heyelan PR #25](https://github.com/ErdemYy/AFET360/pull/25) taslak dalı `codex/landslide-ls-fe-01-research-workspace`. Görsel kabulün dayandığı commit `07c6f768015fbd85e3f1678522f093a440659709` ve [CI 49837185460](https://github.com/ErdemYy/AFET360/actions/runs/49837185460) sonucu **SUCCESS (19/19)**. PR #18 taban ucu `44bc0b6d0055cd35a8713452a38b8845cdcc333e`. Bu kabul kaydı yalnız dokümantasyon değişikliği içerir. Yedi ekran, ana harita bağlantısı, 45 GET API sözleşmesi ve Deprem/Flood tasarım tutarlılığı korunur. PR #25 açık ve taslak kalır.

Dolu canlı PostGIS tarayıcı doğrulaması açık. Raster sunumu `METADATA_ONLY`. Üç hidrolojik faktörün ayrı API tanımı ve beş piksel desteği alanı eksik. Model durumu `MODEL_NOT_TRAINED` ve `NOT_MODEL_READY`. Bilimsel model doğrulaması ve tam WCAG AA denetimi açık. Graphify kapsam doğrulaması ve güncellemesi `NOT_RUN`. Tek-graf politikası korunur.

## Başlangıç ve korunan kapsam

Yerel Git çalışma ağacı temizdi. Main ve üç PR için yerel ve uzak referanslar karşılaştırıldı. Main ucu `01c7b99b243de47cac9e4471cf4b19e30781a492`. Deprem PR #7 ucu `0b73b711016fd99483de24836abb0ea8c3161784` ve Flood PR #13 ucu `77f5d85378033de4301f37698abc9d542a2d1814`. Bu iki dalın PR #18 ile ortak atası main ucu. PR #18 tabanı `44bc0b6d0055cd35a8713452a38b8845cdcc333e`; CI 49775886632 başarıyla sonuçlandı. Deprem yedi, Flood altı rota sunuyor. PR #18 web tabanında ana çalışma alanı ve sistem ekranı bulunuyordu.

Dal `codex/landslide-ls-fe-01-research-workspace`, çalışma ağacı `AFET360-Landslide-Frontend/AFET360`. Commit kapsamı yedi Next.js rotası, salt okunur BFF, sözleşme ve geometri doğrulama, frontend testleri ve teslim belgeleri. Ortak `catalog.ts` ve `map-view.tsx` dosyaları Flood’daki tercih anahtarı ve isteğe bağlı MapLibre yaşam döngüsü geri çağrısını alır. Ana harita menüsü Heyelan girişini Flood’un yedi öğeli mobil yerleşimiyle sunar. Backend diff sayısı sıfır. Deprem ve Flood dallarında değişiklik yok.

## Yedi ekran

| Rota | İçerik ve kapsam |
| --- | --- |
| /landslide | 81 il sicili, canlı PostGIS KPI’ları, Doğu Karadeniz araştırma dağılımı, pilot ve model yeterliliği |
| /landslide/atlas | Türkiye görünümü, il referans merkezleri ve seçili il sınırı, poligon, yaklaşık nokta, aday yamaç birimi, görünürlük, opaklık ve seçim paneli |
| /landslide/history | Sayfalı kanonik aday ve kaynak envanteri, API destekli il, epizot, tetikleyici ve kaynak filtreleri, tarih hassasiyeti ve kaynak/olay bağlantıları |
| /landslide/terrain | Faktör, raster sicili, yamaç adayı, WBM ve SoilGrids araştırma özeti, tekil kayıt piksel desteği |
| /landslide/triggers | Epizot seçimi, UTC kesim zamanı, ayrık öncül ve olay saati grafikleri, saatlik tablo, öncül pencereler, eksik saatler ve ERA5 kapsamı |
| /landslide/analysis | Epizot dağılımı, arazi ve tetikleyici ilişkileri, 13 hazırlık boyutu ve bilimsel engeller |
| /landslide/sources | Aranabilir kaynak sicili, lisans ve üretim hakkı metadata’sı, erişim engelleri ve veri kalitesi |

## Sözleşme ve sınırlamalar

FastAPI OpenAPI ile 45 GET yolu denetlendi. Tarihsel veri kalitesi `/data-quality` kullanır. Proxy iptal, süre, yük boyutu ve sorgu sınırlarını uygular. İzin verilen metadata için sürüm, sınıf, veri kökeni, oluşturma zamanı ve backend sınırlamaları gösterilir. Kısıtlı HydroBASINS crosswalk tarayıcıya açılmaz. Yanıtlardan ham özellikler, dosya yolları ve bağlantı bilgileri ayıklanır.

Atlas görünüm sınırında en fazla 100 tarihsel geometri ve 30 aday birim ister. Geniş kapsamda yakınlaştırma gerekir. İl noktaları sicilden alınan geometrik merkezlerdir. İl sınırı seçilen il için canlı PostGIS üzerinden okunur. Aday pilot bölgeleri sicil metadata’sı olarak görünür. Rasterlar `METADATA_ONLY` durumunda kalır. Fiziksel olay, kaynak satırı, haritalama kapsamı ve geometri rolleri ayrı gösterilir.

Doğu Karadeniz dağılımı ve Rize araştırma özetleri API’den gelir. WBM maske sonuçları LS-3R raporundan alınmış etiketli çevrimdışı özettir. Canlı katalog için PostGIS sayımları kullanılır. Yerel önizlemede gerçek FastAPI metadata yanıtları ve PostGIS erişim hatası birlikte görünür. Bağlı, boş sorgu davranışı test verisiyle sınandı.

Arazi faktör sicili 15 tanım içerir. Koşullandırılmış DEM, D8 ve SCA ayrı tanım olarak sunulmuyor. Piksel desteğinin ayak izi alanı, nominal, kesişen, efektif destek ve nodata alanları tekil kaydın API yanıtında yok. Geçerli piksel ve kapsama oranı geldiğinde gösterilir. Kaynak sicilinde ayrı atıf veya revizyon alanı bulunmadığında ekran Bilinmiyor gösterir. ERA5 saatlik yağış alanı `precipitation_mm`. Yalnızca yılı bilinen üç epizot için saatlik araştırma blokludur. PGA ve PGV için bir hesaplama eklenmedi.

`MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, teyitli bağımsız olay NULL, negatif etiket sayısı 0, tahmin ve resmî uyarı kapalı. API ve LS-4 raporu 2 PASS, 5 PARTIAL ve 6 BLOCKED üzerinde eşleşiyor. Bilimsel doğrulama bu teslimde yapılmadı.

## Kontroller

| Komut | Sonuç |
| --- | --- |
| `python -m pytest tests/landslide -q` | 90 geçti, 8 izole DB veya yerel ham artefakt kontrolü atlandı |
| `python -m scripts.quality Quick` | Lint, mypy, Pytest, uv-lock, TypeScript ve Vitest geçti. İlk bilimsel şema kontrolü Windows CRLF nedeniyle başarısız oldu. Yerel LF üretiminden sonra Git diff boş ve `--check` başarılı |
| `pnpm run test` (Quick) | 20 Vitest testi geçti |
| `AFET360_QUALITY_BUILD=1 pnpm run build` | Next.js üretim derlemesi geçti |
| `python -m scripts.quality Security` | Gitleaks, uv-audit, pnpm-audit, actionlint geçti |
| Deprem ve Flood referans regresyonu | Deprem klavye ve mobil menü testi 1/1. Flood fixture paketi 7/7. Ayrı referans çalışma ağaçları ve mevcut derlemeler kullanıldı |
| Playwright | 4/4 geçti. Yedi rota, 4 genişlik, tema, filtreler, bağlı boş/503, saatlik fixture ve ana çalışma alanının açılışı |
| Full / Integration | Kalıcı PostGIS ve recovery yerelde çalıştırılmadı. İzole DB, migration drift, backup/restore ve tam gerçek platform regresyonu GitHub CI kapsamındadır |

Graphify’da Deprem ve Flood raporları referans uçlarına karşı incelendi. Flood grafında `FloodLayout` sorgulandı. Heyelan LS-4 yerel grafı için kapsam hash manifesti yok. Bu çalışma ağacında kaynak manifesti doğrulanmış bir LS-FE-01 grafı bulunmadığından sonuçlar güncel kaynak ve OpenAPI üzerinden doğrulandı. Kabul kaydında kapsam doğrulaması ve graf güncellemesi `NOT_RUN`. Mevcut tek-graf politikası sürer.

[Ekran kabulü](LS_FE_01_ACCEPTANCE_MATRIX.md) · [Görsel QA](LS_FE_01_VISUAL_QA_REPORT.md) · [Deprem ve Flood karşılaştırması](LS_FE_01_EARTHQUAKE_FLOOD_PARITY_MATRIX.md)
