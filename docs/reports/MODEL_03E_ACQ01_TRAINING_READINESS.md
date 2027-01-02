# AFET360 — MODEL-03E-ACQ-01: Model Eğitimi Hazırlık Kararı

**Tarih:** 2027-01-02 · **Durum:** **`NO_TRAINING_EXECUTED` (`training_executed=false`)** · **Ulusal Operasyonel Yeterlilik:** **`false`**

> [!WARNING]
> Bu fazda **yeni model eğitimi başlatılmamıştır**. Mevcut `LS-P1` (`ls-p1-20261230T143047Z-b8db2e14`) ve `LS-P1R` (`ls-p1r-20270102T104357Z-0541bede`) araştırma modelleri değiştirilmeden korunmuştur.

---

## 1. Değerlendirme Türüne Göre Bilimsel Hazırlık Kararı

| Değerlendirme / Modelleme Yeteneği | Durum | Bilimsel Gerekçe ve Sınır |
| --- | --- | --- |
| **Bağımsız mekânsal holdout** | **`ENABLED` (Katman Ayrımıyla)** | Alt-havza katmanında `1.858` adet `5 km` / `1.730` adet `10 km` pozitif blok (`7` bölge); poligon katmanında `394` adet `5 km` blok (`5` Rize + `389` Kahramanmaraş). |
| **Olay bazlı holdout** | **`PARTIAL` (Tetikleyici Alan Kayması)** | Poligon katmanında Rize **yağış tetiklemeli** (`3` epizot) iken Kahramanmaraş **sismik tetiklemeli** (`1` epizot, 6 Şubat 2023) olduğundan aynı fiziksel tetikleyici içinde çoklu bağımsız olay holdout'u henüz eksiktir. |
| **Nested spatial CV** | **`FEASIBLE_SUBBASIN` / `PARTIAL_POLYGON`** | Alt-havza katmanında `7` bölge üzerinde uygulanabilir; poligon düzeyinde yalnızca `2` ana bölge kümesi vardır (`Rize` vs `GD Anadolu`). |
| **Farklı iller arasında genelleme** | **`FEASIBLE_SUBBASIN` / `LIMITED_POLYGON`** | `1991–2020` alt-havza katmanında `81` ilde leave-region-out / leave-province-out mümkündür; poligon düzeyinde yalnızca yağış→sismik alan kayması test edilebilir. |
| **Zamansal değerlendirme** | **`FEASIBLE_SUBBASIN_1991_2020`** | Görüm vd. (`2026`) veri seti `F1991..F2020` yıllık sütunlarını içerir (`30` yıl kronolojik bölme mümkündür). Poligon katmanında `2017–2023` sınırlı epizotlar vardır. |
| **Positive-Unlabeled (PU) Learning** | **`REQUIRED`** | Her iki yeni veri setinde de `verified_negative_count = 0` olduğundan klasik ikili sınıflandırma yerine PU-learning ve öncül duyarlılık analizi zorunludur. |

---

## 2. Fail-Closed Özellik ve Etiket Blokajları

Yeni ulusal veya çok-bölgesel model eğitimi başlatılmadan önce çözülmesi gereken eksikler:

1. **Toprak Özellikleri (`SoilGrids 2.0 250 m`):** Yalnız `1/81` il (Rize) yerel arşivdedir; `80/81` il eksiktir (`M03E-ACQ-03` ayrı kullanıcı onayı gerektirir).
2. **Ulusal Jeoloji / Litoloji:** Ulusal `MTA 1:100.000` jeoloji katmanı `0/81` ilde erişilebilir (`Zenodo 20532878` yalnızca GD Anadolu çalışma alanı için `14` sınıflı açık litoloji sağlar).
3. **Ulusal Günlük Yağış (`ERA5 105/105`):** Aktif PowerShell `run-loop` süreci devam etmektedir; tamamlanmadan ulusal yağış tetikleyicisi bağlanamaz.
4. **Doğrulanmış Negatif Etiketler:** `0` doğrulanmış negatif etiket nedeniyle kalibre edilmiş heyelan olasılığı veya klasik specificity/precision iddiası üretilemez.
5. **Yağış Tetiklemeli Çok-Bölgesel Poligon Çeşitliliği:** Doğu Karadeniz dışındaki (Batı Karadeniz, Marmara, Doğu Anadolu) yağış tetiklemeli poligon envanterleri hâlâ eksiktir.

---

## 3. Sonraki Kontrollü Araştırma Aşaması Önerisi (Kullanıcı Onayı Gerekir)

- **Seçenek A (0 B yeni indirme, yerel CPU):** Mevcut `114/118` DEM + `TR_subbasins_1991_2020.shp` (`6.473` alt-havza, `1.870` pozitif, `1991–2020`) üzerinde **alt-havza düzeyinde** kronolojik ve mekânsal-bloklu PU araştırma modeli (yalnızca topografik + arazi örtüsü özellikleriyle, eksik toprak/jeoloji sınırları açıkça belirtilerek).
- **Seçenek B (`M03E-ACQ-03`, `80–160 MiB` yeni onay):** `80` il için açık `SoilGrids 2.0` (`CC-BY-4.0`) edinimi sonrası hem alt-havza hem de Kahramanmaraş sismik poligon katmanında çok-bölgesel özellik matrisi üretimi.
- **Sınırlar:** `LightGBM` engeli, `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false` ve bulut aktarımı yapılmaması korunur.
