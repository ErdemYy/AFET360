# AFET360 — Pilot Havza Seçimi ve Dondurulmuş Değerlendirme Kriterleri (FL-1)

**Tarih:** 14 Aralık 2026  
**Kural:** Tüm 4 pilot havza ve 4. pilotun bağımsız holdout statüsü **herhangi bir model eğitiminden önce** nesnel bilimsel kriterlerle dondurulmuştur.

| Pilot ID | Havza / Bölge | İller | UTM CRS | Taşkın Rejimi | Araştırma Rolü |
| --- | --- | --- | --- | --- | --- |
| `pilot-01-western-black-sea` | Batı Karadeniz (Ezine/Bozkurt & Bartın) | Kastamonu, Bartın, Sinop | `EPSG:32636` | Dik vadi ani seli, orografik yağış | `PRIMARY_FLASH_FLOOD_PILOT` |
| `pilot-02-meric-ergene` | Meriç–Ergene (Edirne Taşkın Ovası) | Edirne, Tekirdağ, Kırklareli | `EPSG:32635` | Geniş alüvyal nehir taşkını + sınır aşan | `PRIMARY_FLUVIAL_TRANSBOUNDARY_PILOT` |
| `pilot-03-western-mediterranean` | Batı Akdeniz / Antalya (Aksu & Muğla) | Antalya, Muğla | `EPSG:32636` | Akdeniz konvektif, kentsel/kıyı + Muğla veri yeniden kullanımı | `MEDITERRANEAN_REUSE_AND_URBAN_INTERFACE_PILOT` |
| `pilot-04-lower-seyhan` | **Seyhan Aşağı Havzası (Çukurova)** | Adana, Mersin | `EPSG:32636` | Büyük baraj-regüle kar erimesi+yağış + delta ovası | **`INDEPENDENT_UNSEEN_BASIN_HOLDOUT` (`holdout_protected=true`)** |

## 4. Pilot Seçim Gerekçesi (Lower Seyhan vs. Doğu Karadeniz)
Doğu Karadeniz (Rize/Artvin) ile Seyhan Aşağı Havzası (Adana) beş nesnel kritere göre karşılaştırılmıştır:
1. **Bilimsel Tamamlayıcılık:** Doğu Karadeniz, Pilot 1 (Batı Karadeniz) ile aynı dik kıyı ani sel rejimini tekrarlar. Seyhan Aşağı Havzası ise Toros kar erimesi + Akdeniz yağışı + büyük baraj regülasyonu + ultra-düz Çukurova delta ovası (ölçülen medyan HAND `0,76 m`, TWI `9,53`) ile benzersiz bir hidroklimatik eksen ekler.
2. **Bağımsız Mekânsal Holdout:** Pilot 1–3'ten coğrafi ve hidrolojik olarak tamamen ayrışıktır; `holdout_protected = true` bayrağıyla gelecekteki eğitim sızıntısından korunur.
3. **Veri ve Bütçe Uygunluğu:** `N36E035` (`17,81 MiB`) ve `N37E035` (`42,25 MiB`) Copernicus DEM GLO-30 paftaları FL-1 bütçesi içinde edinilip doğrulanmıştır.
