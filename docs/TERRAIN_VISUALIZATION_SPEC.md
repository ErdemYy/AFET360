# AFET360 — Topografya Görselleştirme ve Kullanıcı Deneyimi Şartnamesi

## 1. Tasarım Korunumu

Phase 3C Frontend, kabul edilmiş Phase 3B / 3B-R profesyonel harita çalışma alanını **baştan tasarlamadan** genişletir:

- Üst menü (6 sekme), AFET360 logosu, tema token'ları (`--panel`, `--raised`, `--edge`, `--text`, `--sub`, `--accent`, `--overlay`), Lucide ikon seti, zaman çubuğu ve mevcut gözlem/grid katmanları korunmuştur.
- Yeni bir CSS çerçevesi veya UI kütüphanesi eklenmemiştir.

## 2. Harita Araçları ve Katman Kontrolleri

- **2B / 3B Geçişi (`toggle-3d`):** MapLibre `setTerrain` etkinleştirir ve kamera eğimini `54°` (3B) / `0°` (2B) olarak günceller (`prefers-reduced-motion` uyumlu).
- **Dikey Abartı (`exaggeration-select`):** Yalnızca 3B aktifken görünür (`1×`, `1.5×`, `2×`, `3×`, varsayılan `1×`). Yalnızca görsel abartıdır; bilimsel yükseklik değerlerini değiştirmez.
- **Topografya Katman Grubu (`TerrainLayerGroup`):** Sol katman panelinde 5 katman (`Yükseklik (DEM)`, `Eğim`, `Bakı`, `Gölgeli Arazi`, `Eşyükselti Çizgileri`), opaklık sürgüleri ve kontur aralığı seçicisi (`100 / 200 / 250 m`).
- **Topografya Lejandı (`TerrainLegend`):** Harita alt-sağda (`justify-self: end`, sol-alttaki `30 km` ölçek çubuğuyla çakışmaz); aktif katmanlara göre 3B abartı bilgisini, yükseklik/eğim/döngüsel bakı renk rampalarını, düz piksel etiketini (`Düz / Yön Tanımsız`) ve kontur aralığını gösterir.

## 3. İnceleme ve Analiz Araçları

- **Grid Inspector — Topografya Sekmesi (`CellTerrainPanel`):** Seçili 10 km veya 5 km hücrede yükseklik min/ort/maks aralığı, P10/P90, Horn eğim özeti, dairesel bakı pusulası (`reliable_direction=false` olduğunda ok gizlenir), kapsam oranları ve `DSM (DTM değil) · EGM2008` metadata'sı.
- **Nokta Örnekleme (`TerrainSamplePanel`):** Haritada tıklanan noktada gerçek 30 m DEM yükseklik, eğim, `nearest_only` bakı, WGS84 koordinat ve bilimsel sınırlama uyarısı.
- **Arazi Profili (`ElevationProfilePanel`):** Haritada 2 nokta arasında gerçek DEM kesit grafiği (SVG), klavye/fare imleç senkronizasyonu, NoData kırılma desteği, toplam mesafe / min / maks / kazanım ve açılabilir veri tablosu.

## 4. Bilimsel Sınırlar ve Atıf

- Harita alt bilgisinde her zaman görünür ve tıklanarak tam metne açılabilen Copernicus DEM GLO-30 atıfı (`© Copernicus DEM GLO-30 (DLR/Airbus/ESA)`) bulunur.
- `DISPLAY_READY` dışındaki durumlarda (`ASSET_MISSING`, `NOT_GENERATED`, ağ hatası) 3B ve topografya araçları güvenle devre dışı kalır ve 2B çalışma alanı kesintisiz çalışmaya devam eder.
