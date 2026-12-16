# LS-FE-01 tarayıcı QA

Chromium’da yedi Heyelan, yedi Deprem ve altı Flood ekranı 1440, 768, 390 ve 320 px genişliklerde açıldı. 1440 ve 390 px Türkçe/koyu, 768 ve 320 px İngilizce/açık olarak çekildi. Playwright sistem temasını ve mobil gezinme odağını ayrıca kontrol eder.

| Heyelan görseli (1440 px) | Veri ortamı |
| --- | --- |
| landslide-overview-1440.png | LIVE_BACKEND metadata + ERROR_STATE PostGIS |
| landslide-atlas-1440.png | LIVE_BACKEND il sicili + ERROR_STATE tarihsel geometri |
| landslide-history-1440.png | LIVE_BACKEND filtre sicilleri + ERROR_STATE PostGIS |
| landslide-terrain-1440.png | LIVE_BACKEND faktör ve araştırma özetleri + ERROR_STATE PostGIS |
| landslide-triggers-1440.png | LIVE_BACKEND epizot sicili + ERROR_STATE PostGIS |
| landslide-analysis-1440.png | LIVE_BACKEND araştırma metadata’sı |
| landslide-sources-1440.png | LIVE_BACKEND kaynak sicili + ERROR_STATE kalite |

Tarayıcı PNG ve ölçüm kayıtları izole worktree içindeki git-ignored `.local` klasöründe. Görsellerde raster katmanı metadata olarak etiketli. Bağlı boş ve saatlik seri fixture ile test edildi. Fixture sonuçları canlı bilimsel sonuç sayılmaz.

320 px İngilizce başlığında ilk ölçümde 151 px yükseklik ve harf kırılması görüldü. 380 px altındaki gezinme düzeni düzeltildi. Son 320 px çekiminde başlık 55 px.

## Kullanıcı görsel kabulü

Erdem, 16 Aralık 2026 tarihinde yerel Heyelan frontend’ini inceleyerek “Bu da tamamdır inceledim güzel.” beyanıyla görsel kabul verdi. Görsel durum **`USER_VISUAL_ACCEPTED`**. Bilimsel ve teknik durum **`REVIEW_REQUIRED_WITH_LIMITATIONS`**. İncelenen commit `07c6f768015fbd85e3f1678522f093a440659709`. [CI 49837185460](https://github.com/ErdemYy/AFET360/actions/runs/49837185460) sonucu **SUCCESS (19/19)**.

Dolu canlı PostGIS tarayıcı doğrulaması ve tam WCAG AA denetimi açık. Raster sunumu `METADATA_ONLY`.
