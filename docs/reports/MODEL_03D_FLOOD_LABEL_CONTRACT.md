# AFET360 — MODEL-03D: Bilimsel Taşkın Etiket Sözleşmesi (5-Sınıflı Ayrım)

- **Tarih:** 1 Ocak 2027
- **Uygulama Modülü:** [flood_data_acquisition.py](file:///C:/Users/Erdem/Documents/AFET360-Model-02/scripts/afet360_training/flood_data_acquisition.py) (`FloodLabelClass`)

---

## 1. Zorunlu 5 Etiket Sınıfı

| # | Kanonik Sınıf (`FloodLabelClass`) | Tanım | Gözlem / Doğruluk Sınıfı | Negatif Etiket Olarak Kullanım |
| :-: | --- | --- | --- | :-: |
| 1 | **`FLOOD_OBSERVED`** | Doğrulanmış yüksek çözünürlüklü uydu veya saha taşkın ayak izi (`CEMS observedEventA`) | Uydu / Saha Gözlemi | Pozitif (`y = 1`) |
| 2 | **`OBSERVED_NO_FLOOD`** | Geçerli uydu gözlem AOI'si (`areaOfInterestA`) içinde, kalıcı su (`hydrographyA`) ve belirsiz maskeler dışlandıktan sonra taşkın gözlemlenmeyen alan | Uydu Gözlemi (Kapsam Kanıtlı) | **Yalnız AOI İçinde Negatif (`y = 0`)** |
| 3 | **`OUTSIDE_OBSERVATION_COVERAGE`** | Uydu/envanter gözlem AOI'si dışında kalan tüm alanlar | Gözlem Kapsamı Dışı | **YASAK (Asla Negatif Değil)** |
| 4 | **`UNCERTAIN_CLOUD_OR_QUALITY`** | Bulut, gölge, SAR layover/radar gölgesi veya kalite bayrağı nedeniyle belirsiz alanlar | Belirsiz / Maskelenmiş | **YASAK (Eğitimden Hariç)** |
| 5 | **`MODEL_HYDROLOGICAL_THRESHOLD_EXCEEDANCE`** | GloFAS v4 akım serisinin eğitim dönemi `P95` gibi hidrolojik eşikleri aşması | **Hidrolojik Model Çıktısı** *(Gözlem Değildir)* | **Uydu/Saha Gözlemi ile Karıştırılamaz** |

---

## 2. `EMSR868` Pilot Örneğinde Gerçek Etiket Dağılımı

| Paket | `FLOOD_OBSERVED` (`km²`) | `OBSERVED_NO_FLOOD` (`km²`) | Toplam Doğrulanmış AOI (`km²`) | Türkiye'nin Geri Kalanı (`~780.043 km²`) |
| --- | ---: | ---: | ---: | --- |
| `EMSR868 AOI01` (Orestiada) | `26,0072` | `865,1802` | `891,1874` | `OUTSIDE_OBSERVATION_COVERAGE` |
| `EMSR868 AOI02` (Feres) | `58,4465` | `688,0950` | `746,5415` | `OUTSIDE_OBSERVATION_COVERAGE` |
| **Toplam Pilot AOI** | **`84,4537`** | **`1.553,2752`** | **`1.637,7289`** | **Asla Negatif Etiketlenmez** |

---

## 3. Çapraz Afet Feature Katmanı ve Sızıntı Engelleri

Mevcut doğrulanmış ortak katmanlar (yeniden indirme `0 B`):
- **Statik Arazi (`FL-1` + `MODEL-01R`):** Eğim, TWI, HAND, `239` L6 / `2.416` L8 havza alanı, drenaj yoğunluğu, `49.900` HydroRIVERS kolu, ESA WorldCover arazi örtüsü.
- **Dinamik Hidrometeoroloji:** `DR-2R..DR-7R` aylık ERA5-Land yağış, toprak nemi, SPI/SPEI/SSMI; `MET-3` mevcut doğrulanmış günlük ERA5 (`1991` + `1992 Tmax`, aktif `run-loop` devam ediyor); `4` pilot GloFAS v4 akım serisi (`1997–2025`).
- **Zorunlu Kronolojik Kural:** Tüm dinamik özellikler için `t_feature <= t_cutoff < t_event`; gelecekteki yağış, toprak nemi veya akım verisinin geçmiş taşkın etiketine sızması kesin olarak yasaktır.
