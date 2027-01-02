# AFET360 — MODEL-03D-R: 4-Pilot, 5-Model, 1/3/7-Günlük Hidrolojik Araştırma Raporu

- **Tarih:** 1 Ocak 2027
- **Run ID:** `fl-glofas-03dr-20270101T152854Z-2d2109c7`
- **Ürün Sınıfı:** **`FL_GLOFAS_PILOT_HYDROLOGICAL_RESEARCH_ARTIFACT`** *(Operasyonel `FL-P3` modeli veya DSİ yer ölçümü değildir!)*
- **Karşılaştırılan 5 Model:** `Persistence`, `Seasonal Climatology`, `AR Ridge`, `Random Forest`, `HistGradientBoosting` *(LightGBM engelli: `lightgbm_blocked=true`)*
- **Vadeler & Embargo:** `1g`, `3g`, `7g` · kronolojik `Train 1997–2015 / Val 2016–2020 / Test 2021–2025`, vade uyumlu `embargo = max(7, h)` gün, yalnız eğitim dönemi ön-işleme ve `P95` eşiği.
- **Test Penceresi Açıklaması:** `2021–2025` test penceresi `MODEL-03D`'de daha önce incelenmiştir; **yeni görülmemiş bağımsız test seti değildir**. Model seçimi yalnızca `Validation (2016–2020)` üzerinde yapılmıştır.
- **Kaynaklar & Parite:** `25,843 s`, Peak OS RSS **`165,027 MiB`** (`<= 2 GiB`), `<= 2` CPU thread, pickle-free NPZ SHA-256 `0e6d0612387895255f197a94263309da391cd5af6e5e8882be906b388a7bd700` (`47.135 B`), reload paritesi **`2.27e-13 <= 1e-6`**.

---

## 1. Test (`2021–2025`) Performans Karşılaştırma Tablosu (`11 / 12` Referans Üstünlüğü)

| Pilot Havza | Vade | Val-Seçili Model | Test RMSE (`m³/s`) | Persistence RMSE | Climatology RMSE | En İyi Ref. Göre İyileşme | MAE (`m³/s`) | `NSE` | `KGE` | Yüksek Akım (`>=P95`) RMSE | `P95` `CSI` | Durum |
| --- | :-: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `pilot-01-western-black-sea` | `1g` | `random_forest` | **`0,6932`** | `0,7585` | `2,9852` | **`+8,61%`** | `0,3836` | `0,9708` | `0,9823` | `1,8654` | `0,7647` | `TRAINED_RESEARCH_PILOT_ONLY` |
| `pilot-01-western-black-sea` | `3g` | `ar_ridge` | **`1,5384`** | `1,6870` | `2,9852` | **`+8,81%`** | `0,9234` | `0,8561` | `0,8971` | `4,8224` | `0,5455` | `TRAINED_RESEARCH_PILOT_ONLY` |
| `pilot-01-western-black-sea` | `7g` | `ar_ridge` | **`2,3796`** | `2,7465` | `2,9852` | **`+13,36%`** | `1,4411` | `0,6556` | `0,7397` | `8,1815` | `0,3548` | `TRAINED_RESEARCH_PILOT_ONLY` |
| `pilot-02-meric-ergene` | `1g` | `ar_ridge` | `35,9959` | **`24,6869`** | `83,8584` | `-45,81%` | `7,5448` | `0,7911` | `0,8636` | `77,5500` | `0,6585` | **`BASELINE_NOT_BEATEN`** |
| `pilot-02-meric-ergene` | `3g` | `ar_ridge` | **`50,7247`** | `51,4554` | `83,8584` | **`+1,42%`** | `22,6118` | `0,5851` | `0,7772` | `211,2943` | `0,1739` | `TRAINED_RESEARCH_PILOT_ONLY` |
| `pilot-02-meric-ergene` | `7g` | `hist_gradient_boosting` | **`62,2449`** | `74,4638` | `83,8584` | **`+16,41%`** | `34,5747` | `0,3752` | `0,4937` | `304,4329` | `0,0000` | `TRAINED_RESEARCH_PILOT_ONLY` |
| `pilot-03-western-mediterranean` | `1g` | `random_forest` | **`6,9491`** | `7,5070` | `18,8448` | **`+7,43%`** | `1,8366` | `0,8473` | `0,9055` | `42,3861` | `0,6905` | `TRAINED_RESEARCH_PILOT_ONLY` |
| `pilot-03-western-mediterranean` | `3g` | `ar_ridge` | **`12,3034`** | `13,9485` | `18,8448` | **`+11,79%`** | `4,2011` | `0,5214` | `0,6469` | `74,8969` | `0,2245` | `TRAINED_RESEARCH_PILOT_ONLY` |
| `pilot-03-western-mediterranean` | `7g` | `ar_ridge` | **`14,5905`** | `17,8668` | `18,8448` | **`+18,34%`** | `6,5281` | `0,3269` | `0,4695` | `80,9675` | `0,0233` | `TRAINED_RESEARCH_PILOT_ONLY` |
| `pilot-04-lower-seyhan` *(Holdout)* | `1g` | `ar_ridge` | **`3,4332`** | `4,1141` | `34,9843` | **`+16,55%`** | `1,5953` | `0,9785` | `0,9889` | `15,3676` | `0,8462` | `TRAINED_RESEARCH_PILOT_ONLY` |
| `pilot-04-lower-seyhan` *(Holdout)* | `3g` | `ar_ridge` | **`8,1878`** | `8,8915` | `34,9843` | **`+7,91%`** | `4,4859` | `0,8778` | `0,9259` | `39,3182` | `0,2353` | `TRAINED_RESEARCH_PILOT_ONLY` |
| `pilot-04-lower-seyhan` *(Holdout)* | `7g` | `ar_ridge` | **`11,5564`** | `12,9671` | `34,9843` | **`+10,88%`** | `7,0479` | `0,7566` | `0,8473` | `45,3679` | `0,0588` | `TRAINED_RESEARCH_PILOT_ONLY` |

---

## 2. Bilimsel Yorum ve Fiziksel Sınırlar

1. **Vade Uzadıkça Yüksek Akım (`P95`) Beceri Düşüşü:** Sadece geçmiş debi serisine dayalı modeller `1g` vadede yüksek `NSE`/`KGE` (`0,85–0,99`) ve `P95 CSI` (`0,66–0,85`) verirken, `7g` vadede `P95 CSI` `0,00–0,35` bandına düşmektedir. Bu sonuç, orta vadeli (`3–7g`) taşkın tepe tahmini için meteorolojik yağış tahmini (NWP) ve kar erimesi girdilerinin fiziksel olarak zorunlu olduğunu gösterir.
2. **Sınır Aşan Aşırı Pikler (`pilot-02-meric-ergene` `1g`):** Log-doğrusal AR Ridge keskin sınır aşan taşkın piklerinde Persistence'ın gerisinde kalmıştır (`BASELINE_NOT_BEATEN`); bu havza için Bulgaristan memba akım/yağış bilgisi kritik önemdedir.
3. **Sınır Koruması:** Bu çalışma `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`, `validated_inundation_prediction=false` etiketleriyle yalnızca araştırma çıktısıdır; DSİ ölçümü veya operasyonel taşkın tahmini değildir.
