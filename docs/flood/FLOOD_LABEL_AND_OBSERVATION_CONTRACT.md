# AFET360 — Hedef Değişken, Etiket Sözleşmesi ve Gözlem Uygunluğu

**Sürüm:** 1.0 (Phase FL-0)  
**Tarih:** 12 Aralık 2026  
**İlgili Politika:** [Bilimsel Sınırlar](../SCIENTIFIC_BOUNDARIES.md) · [Zaman Semantiği](../TEMPORAL_SEMANTICS.md)

---

## 1. Dokuz Ayrı Hedef Değişken Sözleşmesi

AFET360 Sel Modülünde aşağıdaki dokuz hedef değişken birbirinin yerine kullanılamaz; her biri ayrı şema alanı, birim, zaman penceresi ve köken (provenance) kaydı taşır:

| # | Hedef Değişken (`target_type`) | Birim / Tip | Köken Sınıfı | Açıklama |
| --- | --- | --- | --- | --- |
| 1 | `observed_flood_extent` | Poligon / İkili Raster (m²) | `OBSERVED` | Uydu (GFM/CEMS/S1-S2) veya saha ölçümüyle doğrulanmış su yayılımı |
| 2 | `confirmed_historical_flood_event` | Olay Kaydı (boolean + güven) | `OBSERVED` | Çok kaynaklı doğrulanmış tarihsel taşkın olayı (SYGM/AFAD/CEMS/literatür) |
| 3 | `observed_river_discharge` | m³/s | `OBSERVED` | Fiziksel akım gözlem istasyonu (DSİ AGİ / GRDC) ölçümü |
| 4 | `threshold_exceedance` | İkili / Olasılık (`Q > Q_T`) | `DERIVED` / `MODEL_ESTIMATED` | Belirli bir dönüş periyodu ($Q_2, Q_5, Q_{20}$) eşiğinin aşılması |
| 5 | `flood_susceptibility` | Sürekli skor `[0, 1]` veya sınıf | `MODEL_ESTIMATED` | Statik/yarı-statik topoğrafik ve hidrolojik yatkınlık |
| 6 | `simulated_inundation_extent` | Poligon / Raster | `SIMULATED` | 2B hidrolik model (HEC-RAS/LISFLOOD-FP) senaryo yayılımı |
| 7 | `simulated_flood_depth` | Metre (m) | `SIMULATED` | 2B hidrolik model koşullu su derinliği çıktısı |
| 8 | `forecast_discharge` | m³/s (deterministik veya topluluk) | `FORECAST` | GloFAS veya yerel hidrolojik modelin ileriye dönük debi öngörüsü |
| 9 | `unknown_observation_status` | Enum | `UNKNOWN` | Gözlem kapsamı veya doğrulama kanıtı bulunmayan durum |

---

## 2. Zorunlu Gözlem Uygunluğu ve Etiket Ayrımı (`observation_status`)

Her mekânsal birim (piksel, su toplama alanı veya havza) ve zaman penceresi için aşağıdaki 6 durum kesin biçimde ayrılır:

| Statü | Tanım | Model Eğitiminde Kullanım |
| --- | --- | --- |
| `OBSERVED_POSITIVE` | Güvenilir uydu (kalıcı su maskesi düşülmüş, exclusion dışı) veya doğrulanmış resmî/akademik gözlemle taşkın saptanmış alan | Pozitif eğitim/test etiketi |
| `OBSERVED_NEGATIVE` | Geçerli uydu geçişi (`footprint` içi, bulutsuz / SAR `exclusion_mask` dışı) veya aktif akım istasyonu eşik altı ölçümüyle **taşkın olmadığı kanıtlanmış** alan | Negatif eğitim/test etiketi |
| `UNKNOWN` | Olay raporu yok, uydu geçişi veya istasyon gözlemi bulunmuyor | **EĞİTİMDE NEGATİF ETİKET OLARAK KULLANILAMAZ** |
| `INSUFFICIENT_COVERAGE` | Uydu geçişi var ancak radar gölgesi, layover, yoğun bitki örtüsü, kentsel çift-yansıma veya bulut örtüsü nedeniyle gözlem geçersiz | **MASKELENİR (Eğitim/test dışı)** |
| `SIMULATED` | Hidrolik veya hidrolojik simülasyon çıktısı | **ASLA GÖZLENMİŞ YER GERÇEĞİ (GROUND TRUTH) YERİNE KONMAZ** |
| `MODEL_ESTIMATED` | Reanaliz (GloFAS-ERA5) veya ML model tahmini | Yalnız referans / model-içi kıyaslama (açıkça etiketlenir) |

---

## 3. Bilimsel Kırmızı Çizgiler

1. **Rapor Yokluğu = Taşkın Yokluğu Değildir:** Bir ilçede veya havzada tarihsel olay raporu bulunmaması o bölgenin taşkın yaşamadığını kanıtlamaz (raporlama yanlılığı).
2. **Uydu Gözlemi Yokluğu = Kuru Alan Değildir:** Sentinel-1 6–12 günde bir geçer; 4 saatlik bir ani sel iki geçiş arasında tamamen kaybolabilir. Eksik uydu görüntüsü `UNKNOWN` olarak kaydedilir.
3. **Simülasyon != Gözlem:** 2B hidrolik model haritaları ML modeli eğitmek için sessizce yer gerçeği yerine kullanılamaz.
4. **Zamansal ve Mekânsal Hizalama:** Her etiket `observed_at` (UTC), `valid_from`/`valid_to`, `spatial_uncertainty_m`, `source_dataset_id`, `source_revision_id` ve `provenance_record_id` alanlarını zorunlu taşır.
