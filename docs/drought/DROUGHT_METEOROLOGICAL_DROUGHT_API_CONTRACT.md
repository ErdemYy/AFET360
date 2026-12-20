# DROUGHT-2 — Meteorolojik Kuraklık API Sözleşmesi

Önek: `/api/v1/drought/meteorological`. Tümü salt okunur `GET`. Mevcut 33 endpoint korunur; 20 yeni endpoint eklenmiştir (toplam 53, gerçek OpenAPI'den doğrulanır).

Ortak davranış: boş DB → `database_status = CONNECTED_EMPTY`; DB erişilemez → `503`; `limit` 1..200, `offset ≥ 0`; `statement_timeout = 5000 ms`; geçersiz `ym` biçimi `422`. Sayılar DB'den gelir, koda sabitlenmez. `official_drought_declaration=false`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`.

| Rota | İçerik |
| --- | --- |
| `/overview` | Sayımlar, pencereler, yöntem sürümü, bayraklar |
| `/definitions` | Yöntem sürümleri, kuyruk kırpma ε, NULL≠kuraklık değil |
| `/spi` | Mekânsal özet SPI kayıtları (pencere, varlık, baseline filtreleri) |
| `/spi/timeseries` | Varlık için zaman serisi (`start_ym`/`end_ym`) |
| `/spi/assets` | Ölçülü dizi dosyası meta verisi (karo endpoint'i değildir, native çözünürlük) |
| `/spi/coverage` | Pencere bazlı aday/uygun/hariç hücre ve fit sayıları |
| `/anomalies`, `/percentiles`, `/deficits` | Yağış anomalisi, normalin yüzdesi, açık (referans ortalaması 0 ise yüzde `NULL`) |
| `/episodes`, `/episodes/{episode_id}` | `RESEARCH_INDICATOR_EPISODE` kayıtları, bulunamazsa `404` |
| `/provinces`, `/basins` | 81 il ve 115 HydroBASINS EU L6 (resmî 25 SYGM havzası değildir) |
| `/severity`, `/area-summary` | Şiddet alanları, iki payda |
| `/baselines`, `/fit-quality` | Baseline artifact, dağılım uygunluk tanıları |
| `/comparisons` | Çok kaynaklı karşılaştırma (bağımsız gerçek iddiası yok) |
| `/limitations`, `/map/layers` | Sınırlamalar, katman meta verisi |

Değişmeyen sözleşmeler: ham raster BYTEA servis edilmez; meta veri kaydı görüntülenebilir karo gibi sunulmaz; hücre-SPI özeti ile bölgesel yağış SPI'ı ayrı etiketlenir. Codex için uyumluluk: mevcut rotalarda kırıcı değişiklik yoktur; yalnız yeni rotalar eklenmiştir.
