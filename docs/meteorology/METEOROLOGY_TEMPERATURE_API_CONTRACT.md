# AFET360 — MET-4 Sıcaklık Ekstremleri Salt Okunur API Sözleşmesi & Codex Frontend Handoff

**Toplam Meteoroloji Uç Noktası:** `61` (`50` mevcut MET-0..MET-3 + `11` yeni MET-4).  
**Politika:** Salt okunur (`GET`), `afet360_app` SELECT-only, `5000ms` sorgu zaman aşımı, `is_synthetic=false` varsayılan filtresi, boş DB'de dürüst `CONNECTED_EMPTY` (çevrimdışı istasyon sayıları asla canlı DB sayısı olarak sunulmaz).

## 1. Yeni 11 Uç Nokta (`/api/v1/meteorology/temperature/*`)

| Uç Nokta | Kaynak | Açıklama |
| :--- | :--- | :--- |
| `GET /api/v1/meteorology/temperature/overview` | Live DB | Kalıcı çalıştırma/epizot/metrik sayıları + `era5_acquisition_status=PARTIAL_PENDING_CDS_QUEUE`, `official_warning=false`, `model_status=MODEL_NOT_TRAINED` |
| `GET /api/v1/meteorology/temperature/definitions` | Metadata | 13 kavram sicili, 10 araştırma epizot tanımı (`hw_*`, `cw_*`, `compound_*`) ve EHF/Heat-Stress fizibilite tablosu |
| `GET /api/v1/meteorology/temperature/heatwaves` | Live DB | Sıcak hava dalgası araştırma epizotları (`definition_id`, `entity_id`, `year`, `include_synthetic`, sayfalama) |
| `GET /api/v1/meteorology/temperature/cold-waves` | Live DB | Soğuk hava dalgası araştırma epizotları (`crosses_calendar_year` dahil) |
| `GET /api/v1/meteorology/temperature/episodes/{episode_id}` | Live DB | Tek epizot detayı (yoksa `404`) |
| `GET /api/v1/meteorology/temperature/frost` | Live DB | Yıllık `FD`, `ID`, ilkbahar son don / sonbahar ilk don ve don-serbest süre |
| `GET /api/v1/meteorology/temperature/tropical-nights` | Live DB | Yıllık `TR` (`TN > 20,0 °C`) ve tamlık statüsü |
| `GET /api/v1/meteorology/temperature/compound-heat` | Live DB | Aynı tarih eşleşmeli bileşik gündüz/gece sıcaklık epizotları |
| `GET /api/v1/meteorology/temperature/stations` | Live DB | İstasyon bazlı `TX90p`/`TN10p`/`TN90p` DOY kapsamı ve uygunluk bayrakları |
| `GET /api/v1/meteorology/temperature/coverage` | Live DB | Uygun istasyon sayıları + `national_continuous_grid_available=false`, `single_station_represents_whole_province=false` |
| `GET /api/v1/meteorology/temperature/quality` | Live DB | MET-4 veri kalitesi ve bilimsel sınır kapısı kayıtları |

## 2. Gelecekteki Codex Temperature Research Frontend Handoff Notları
- `apps/web/` bu PR'da sıfır değişiklikle dondurulmuştur.
- Earthquake, Flood ve Landslide tasarım sistemi korunarak gelecekteki Codex ekranı:
  1. `CONNECTED_EMPTY` durumunda dürüst boş durum + ERA5 kuyruk rozeti göstermelidir.
  2. Epizot tanım seçicisi (`3/5/6 gün` yerel yüzdelik vs sabit `35 °C` / `0 °C`) sunmalıdır.
  3. Her zaman `Araştırma Çıktısı — Resmî MGM Uyarısı Değildir` ve `Sağlık/Tarımsal Hasar Tahmini Değildir` rozetlerini görünür tutmalıdır.
