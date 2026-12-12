# AFET360 — Bilimsel Model Seçimi ve Yöntem Araştırması

**Sürüm:** 1.0 (Phase FL-0)  
**Tarih:** 12 Aralık 2026  
**İlke:** Modeller popülerliklerine göre değil; fiziksel uygunluk, mevcut gerçek veriyle fizibilite, açıklanabilirlik, hesaplama bütçesi (CPU önceliği) ve doğrulanabilirlik ölçütlerine göre değerlendirilir. FL-0'da gerçek model eğitimi yapılmaz.

---

## Görev A — Taşkın Duyarlılık Haritalama (Flood Susceptibility Mapping)

> **Bilimsel Uyarı:** Duyarlılık haritası bir bölgenin statik/yarı-statik jeomorfolojik ve hidrolojik yatkınlığını ölçer; **kısa vadeli taşkın tahmini değildir**.

| Aday Yöntem | Güçlü Yönler | Sınırlamalar | CPU / Veri Uygunluğu | AFET360 Önerisi |
| --- | --- | --- | --- | --- |
| **Fiziksel Tarama (HAND + TWI Eşiği)** | Sıfır eğitim etiketi gerektirir, fiziksel şeffaf referans | Yağış/toprak/kentsel etkileşimi yakalayamaz | Çok Yüksek | **Zorunlu Referans (Baseline 1)** |
| **Lojistik Regresyon (L2 Regularize)** | Yorumlanabilir, düşük aşırı öğrenme, doğal olasılık | Doğrusal olmayan etkileşimlerde sınırlı | Çok Yüksek | **Zorunlu Referans (Baseline 2)** |
| **Genelleştirilmiş Toplamsal Modeller (GAM)** | Doğrusal olmayan düzgün etkiler, yüksek açıklanabilirlik | Yüksek dereceli etkileşimlerde manuel tasarım | Yüksek | **İkincil Aday** |
| **Random Forest** | Sağlam, düşük hiperparametre hassasiyeti | Mekânsal ekstrapolasyonda zayıflayabilir, kalibrasyon gerekir | Yüksek | **Birincil Aday 1** |
| **LightGBM / XGBoost** | Tabular jeo-veride güçlü, eksik değer yönetimi | Küçük veri setinde aşırı öğrenme riski; sıkı mekânsal CV şart | Yüksek (CPU hızlı) | **Birincil Aday 2 (Kalibrasyonla)** |

---

## Görev B — Yağış–Akış Modelleme (Rainfall-Runoff Modeling)

| Model | Parametre / Karmaşıklık | Gözlenmiş Debi Gereksinimi | Lisans / Otomasyon | AFET360 Değerlendirmesi |
| --- | --- | --- | --- | --- |
| **GR4J** (`FL-REF-14`) | 4 parametre (yalın, günlük) | Havza kalibrasyonu için AGİ/GloFAS gerekir | Açık algoritma (Python/R) | **Birincil Kavramsal Aday** (düşük veri yükü, yüksek tekrarlanabilirlik) |
| **HBV / HBV-light** (`FL-REF-15`) | ~10–15 parametre (kar erimesi modülü var) | Günlük yağış + sıcaklık + gözlem debisi | Açık algoritma (Python) | **Birincil Kar-Baskın Havza Adayı** (Doğu Anadolu / Toros / Karadeniz) |
| **HEC-HMS** | Çoklu yöntem, olay + sürekli | Detaylı havza & gözlem kalibrasyonu | Ücretsiz (USACE), ancak otomasyon ağır | İsteğe bağlı olay çalışması (FL-6 dışı) |
| **SWAT+** (`FL-REF-16`) | Yüzlerce parametre, arazi/toprak detaylı | Çok yüksek yerel veri ve kalibrasyon yükü | Açık kaynak (GPL) | **FL-6'da Ertelendi** (veri kıtlığı ve parametre belirsizliği nedeniyle) |

**Kritik Kısıt:** DSİ AGİ gözlem debileri kısıtlı olduğundan (`RESTRICTED`), yağış-akış kalibrasyonu yalnızca gözlem verisi temin edilebilen havzalarda veya açıkça `MODEL_BENCHMARK_AGAINST_GLOFAS` etiketiyle yapılır.

---

## Görev C — Nehir Debisi Öngörüsü (Discharge Forecasting)

| Aday Yaklaşım | Bilimsel Rol | Veri ve Hesaplama Gereksinimi | AFET360 Kararı |
| --- | --- | --- | --- |
| **Kalıcılık (Persistence) & Mevsimsel Klimatoloji** | Zorunlu sıfır-beceri referansları | Mevcut GloFAS/AGİ geçmişi | **Zorunlu Referans (Baseline)** |
| **GloFAS v4 Topluluk Öngörüleri** (`FL-REF-20`) | Hazır fiziksel-dağıtık olasılıksal küresel öngörü | EWDS / Open-Meteo API | **Birincil Ulusal Referans ve Aday** |
| **İstatistiksel Zaman Serisi / Gradient Boosting (Lag Özellikli)** | Hızlı CPU tabanlı yerel hata düzeltme (post-processing) | Havza yağış + öncül debi + toprak nemi | **Birincil Aday (FL-6)** |
| **LSTM / Temporal Convolutional Networks (TCN)** (`FL-REF-17..19`) | Çok-havzalı (large-sample) ölçümsüz havza transferi | Çok sayıda havza + uzun seri gerekir; CPU'da sınırlı | **İsteğe Bağlı / Koşullu** (yalnız klasik modeller ve yeterli çok-havzalı veri doğrulandıktan sonra) |

---

## Görev D — Hidrolik Taşkın Yayılım Modelleme (Hydraulic Inundation Modeling)

| Model | Fiziksel Yaklaşım | Lisans & Otomasyon | Ulusal Ölçek Fizibilitesi | Pilot Kesit Fizibilitesi |
| --- | --- | --- | --- | --- |
| **HEC-RAS 2D** | 2B sığ su / difüzyon dalgası | Ücretsiz (USACE), Windows GUI/CLI; Linux CI zor | **UYGULANAMAZ** | `RESEARCH_SCENARIO_ONLY` (Bozkurt/Meriç seçili kesit) |
| **LISFLOOD-FP** (`FL-REF-23`) | 2B ataletli sığ su (hızlı raster) | Akademik/araştırma lisansı kontrol edilmeli | **UYGULANAMAZ** | `RESEARCH_SCENARIO_ONLY` |
| **TELEMAC-2D** | Sonlu elemanlar 2B hidrodinamik | Açık kaynak (GPL) | **UYGULANAMAZ** | Yüksek kurulum/hesap maliyeti |
| **ANUGA** | Sonlu hacimler 2B (Python/C) | Açık kaynak (GPL) | **UYGULANAMAZ** | Açık kaynak otomasyona en yakın pilot aday |

**Kesin Sınır:** Copernicus DEM GLO-30 bir yüzey modelidir (DSM), nehir batimetrisi ve köprü/menfez kesitlerini içermez. Bu nedenle **ulusal ölçekte yüksek çözünürlüklü 2B hidrolik simülasyon uygulanabilir değildir**. Hidrolik çıktılar yalnız pilot kesitlerde ve zorunlu `SIMULATED` etiketiyle üretilebilir.

---

## Görev E — Uydu Tabanlı Taşkın Tespiti (Satellite Flood Detection)

1. **Aşama 1 (Birincil — FL-4):** Hazır, çok-algoritmalı **Copernicus GFM (20 m)**, **CEMS Rapid Mapping** ve **JRC GSW** kalıcı su maskesi birleşimi.
2. **Aşama 2 (İkincil — Pilot Olaylar):** Sentinel-1 RTC (Planetary Computer / CDSE) üzerinde arazi-bilinçli (HAND + eğim gölge maskesi) SAR geri saçılım değişim tespiti (Otsu/ki-kare eşikleme + JRC kalıcı su dışlama; `FL-REF-27`, `FL-REF-28`).
3. **Aşama 3 (İsteğe Bağlı — Koşullu):** Denetimli segmentasyon (U-Net; `FL-REF-30`) yalnızca yeterli bağımsız yer gerçeği (CEMS/saha) toplandıktan sonra araştırma deneyi olarak değerlendirilir.

---

## Görev F — Aşırı Değer İstatistiği (Extreme Event Statistics)

- **Yöntemler:** Yıllık Maksimum Serisi (AMS) için **Genelleştirilmiş Aşırı Değer (GEV)** dağılımı; Eşik Üstü Pikler (POT) için **Genelleştirilmiş Pareto Dağılımı (GPD)** (`FL-REF-43`).
- **Örneklem ve Varsayım Kuralları:**
  - En az `>= 20–30` yıllık seri olmadan 50/100 yıllık dönüş periyodu (return period) noktası güvenilir kabul edilmez; her tahmin parametrik/bootstrap **%95 güven aralığı** ile sunulur.
  - İklim değişikliği ve arazi kullanımı değişimi nedeniyle **durağanlık dışılık (nonstationarity)** testi (Mann–Kendall / zaman-bağımlı konum parametresi) raporlanır.
  - Baraj regülasyonlu havzalarda doğal aşırı değer dağılımı varsayımının bozulduğu açıkça belirtilir.
