# AFET360 — MODEL-03E-ACQ-03: Heyelan Model Hazırlığının Güncellenmesi

**Tarih:** 2027-01-02 · **Yeni Model Eğitimi:** **`false`** · **Ulusal Operasyonel Yeterlilik:** **`false`**

> [!IMPORTANT]
> `81 / 81` ilde `12` katmanlı `250 m` SoilGrids 2.0 ortak toprak katmanının tamamlanması önemli bir özellik açığını kapatmıştır; ancak **bağımsız olay azlığı**, **`0` doğrulanmış negatif etiket** ve **ulusal `MTA` jeoloji/litoloji engeli** tek başına toprak özellikleriyle ortadan kalkmaz.

---

## 1. Tetikleyici Alanına Göre Ayrıştırılmış Heyelan Hazırlık Durumu

| Araştırma Ürünü / Tetikleyici Alanı | Etiket Desteği (`MODEL-03E-ACQ-01`) | Yeni SoilGrids 2.0 Desteği (`ACQ-03`) | Kalan Bilimsel Engeller | Hazırlık Durumu |
| --- | --- | --- | --- | --- |
| **Yağış kaynaklı heyelan poligon duyarlılığı** | Rize: `1.204` poligon (`3` epizot, `%94,3` tek 2017 epizodu, `5` `5 km` blok) | `81/81` il tam (`soc` ve `cfvo` Rize'ye eklendi) | Rize dışı yağış poligonu yok; `0` doğrulanmış negatif; ulusal `MTA` jeoloji `0/81`; günlük `ERA5` devam ediyor | **`PILOT_RESEARCH_ONLY` (`LS-P1`/`LS-P1R` korundu)** |
| **Deprem kaynaklı (coseismic) heyelan duyarlılığı** | Kahramanmaraş 2023: `9.571` poligon (`1` ana sismik epizot, `10` il, `389` `5 km` blok) | **`10/10` il tam** (`12` katman) + `14` sınıflı GD çalışma alanı litolojisi | Tek büyük sismik epizot (farklı deprem epizotlarında dış doğrulama yok); `0` doğrulanmış negatif; PGA/PGV sismik sarsıntı katmanı ayrıca gerekir | **`SEISMIC_CASE_STUDY_READY_NO_TRAINING_YET`** |
| **Ulusal alt-havza istatistiksel araştırması (`1991–2020`)** | `1.870` pozitif alt-havza (`L_b > 0`), `8.265` yıllık kayıt, `81` il, `7` bölge (`4.603` `UNLABELED`) | **`81/81` il & `139` Türkiye içi L6 havza tam** (`12` katman) | Yıllık alt-havza çözünürlüğü (tekil yamaç poligonu değil); `0` doğrulanmış negatif (PU zorunlu); ulusal `MTA` jeoloji `0/81` | **`NATIONAL_SUBBASIN_PU_RESEARCH_READY`** |

---

## 2. Korunan Modeller ve Sonraki Onaylı Bilimsel Adım Önerisi

- Mevcut `LS-P1` (`ls-p1-20261230T143047Z-b8db2e14`) ve `LS-P1R` (`ls-p1r-20270102T104357Z-0541bede`) araştırma modelleri değiştirilmeden korunmuştur.
- **Sonraki Kontrollü Araştırma Seçeneği (`0 B` yeni harici indirme, kullanıcı onayı gerekir):** Mevcut `114/118` DEM + `81/81` SoilGrids 2.0 (`12` katman) + `TR_subbasins_1991_2020.shp` (`6.473` alt-havza, `1.870` pozitif) üzerinde kronolojik (`1991–2020`) ve bölge-dışarıda-bırakmalı (leave-region-out) **ulusal alt-havza PU duyarlılık araştırması** (`NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`).
