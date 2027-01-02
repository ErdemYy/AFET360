# AFET360 — MODEL-03E-ACQ-03: Ulusal Toprak Kapsam Matrisi (81 İl ve Havzalar)

**Tarih:** 2027-01-02 · **Çözünürlük:** Native `250 m` (`EPSG:152160` eşit alanlı IGH)

> [!IMPORTANT]
> `81 / 81` ilde doğrulanmış SoilGrids 2.0 verisinin bulunması **ulusal toprak arşivi tamamlanmasını** ifade eder; **81 il heyelan veya sel modeli yeterliliği** anlamına gelmez.

---

## 1. Coğrafi Referans Kapsam Özeti

| Coğrafi Referans Katmanı | Toplam Birim | Doğrulanmış SoilGrids 2.0 Kapsamı | Not |
| --- | ---: | ---: | --- |
| **Türkiye İlleri (`FL-1 provinces_index.json`)** | `81` | **`81 / 81` (`%100,0`)** | Tüm `12` katman (`clay`, `sand`, `silt`, `bdod`, `soc`, `cfvo` × `0-5cm`, `30-60cm`), `bdod > 0` maskeli |
| **HydroBASINS L6 (`FL-1 hydrobasins_l6_index.json`)** | `239` | **`139 / 239`** (`%100` Türkiye içi `115` çekirdek havza dahil) | Kalan `100` havza Türkiye kuzey/doğu sınırı dışındaki Kafkasya/komşu ülke sınır aşan havzalarıdır (`lat > 42,2° N`) |
| **HydroBASINS L8 (`FL-1 hydrobasins_l8_index.json`)** | `2.416` | Dizinlendi (`34` ulusal `250 m` paftadan talep anında çıkarılabilir) | Çift sayımı önlemek için L6 ile birleştirilmez |
| **`10 km` Ulusal Araştırma Gridi** | Mevcut | `34` ulusal `250 m` IGH paftasıyla tam kapsanır | Native `250 m` kaynak çözünürlüğü etiketi korunur |
| **Rize Yamaç Birimleri (`LS-P1` / `LS-P1R`)** | `4.430` | Mevcut `24/24` Rize arşivi korundu (`0 B`) + ulusal `soc`/`cfvo` eklendi | Mevcut `LS-P1` / `LS-P1R` girdileri değiştirilmedi |
| **Kahramanmaraş Sismik Poligon Kapsamı (`MODEL-03E-ACQ-01`)** | `9.571` poligon (`10` il) | **`10 / 10` il tam kapsandı** (`12/12` katman) | Yalnız mevcut gerçek poligon geometrileriyle eşleştirilir |
| **Copernicus DEM GLO-30 (`114/118` pafta)** | `76` tam + `5` kısmi il | `0 B` yeni DEM indirmesi | `250 m` toprak verisi `30 m` olarak yapay ölçeklenmez |

---

## 2. İşlenmiş Ulusal Özellik Dosyaları (SHA-256 Doğrulanmış)

- `.local/research/soil/model03e_acq03/processed/province_81_soil_features.json` — SHA-256: `3e65d073434200f2bee1d0f7d23fb3b788a5cbc50a44e48a9050851a3713b5c3`
- `.local/research/soil/model03e_acq03/processed/hydrobasins_l6_soil_features.json` — SHA-256: `9ab30d50d23975b7183841f42a2d6ad61581ae3b9cf3937efa9aa7e08218ad9e`
- `.local/research/soil/model03e_acq03/processed/shared_soil_feature_registry.json` — SHA-256: `c7e73d512f422f3ee74e015efaf6cf4687b47dea71ad8b3e03ee46cac50fcd70`
