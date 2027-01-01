# AFET360 — MODEL-03B Zamansal Sızıntı, Embargo ve Rolling-Origin Doğrulama Raporu

- **Tarih:** 1 Ocak 2027 · **Run ID:** `dr-p2-national-20270101T131420Z-4c277c3f`

---

## 1. İndeks Dağılım Sızıntısı Denetimi (`1991–2015` Train-Only vs `1991–2020` Sabit Referans)

Önceden hesaplanmış V2/V3 kuraklık indeksleri (`DR-2R`, `DR-3R`, `DR-4R`, `DR-7R`) WMO `1991–2020` referans dönemine göre fit edildiği için `2016–2020` doğrulama penceresiyle 5 yıllık dağılım örtüşmesi taşır.

- **Sıfır-Sızıntı Yeniden Fit (`SPI-1/3/6/12` ve `SSMI-3`):** Ham aylık ERA5-Land `tp` ve kök bölgesi `swvl` dizilerinden Gringorten ampirik normal kantil dönüşümü **yalnızca `1991–2015` eğitim döneminde** fit edilip `2016–2025`'e uygulandı. Birim test `test_train_only_index_refit_has_zero_future_distribution_leakage` ile `2016–2025` verisini `5×` bozmanın `1991–2015` fit'ini `0.0` (`atol=1e-12`) etkilediği kanıtlandı.
- **Nicel Sapma Ölçümü (`SPI-3` Train-Only vs V2 Sabit `1991–2020`):**
  - `2016–2020` Validation: ortalama mutlak fark **`0,1617`**, en büyük fark **`1,0206`**.
  - `2021–2025` Test: ortalama mutlak fark **`0,6041`**, en büyük fark **`5,7463`** *(son 5 yıldaki şiddetli kuraklaşma kuyruğu)*.
- **Şeffaf Bildirim (`SPEI-3` ve `SRI-3`):** Ham PET/akış yeniden fit'i yapılmadan aktif V2/V3 serileri kullanıldığı için `PRECOMPUTED_1991_2020_BASELINE_DISCLOSED` etiketiyle açıkça işaretlendi.

---

## 2. `embargo >= max(L, k - 1)` Sözleşmesi ve `DR-P1` Dönem İlişkisi

- **Zorunlu Embargo:** Tüm ürünlerde eğitim sonu (`2015-12`) ile doğrulama başlangıcı ve doğrulama sonu (`2020-12`) ile test başlangıcı arasına `embargo = max(L, k - 1)` ay konuldu (`SPI-3`: `L1/L2 → 2 ay`, `L3 → 3 ay`, `L6 → 6 ay`; `SPI-6`: `5–6 ay`; `SPI-12`: `11 ay`). Böylece hedef penceresiyle çakışan hiçbir geçmiş gözlem sınır aşımı yapmamıştır.
- **`DR-P1` Dönem Örtüşmesi Açıklaması:** `2021–2025` test dönemi daha önce `DR-P1` ulusal ortalama SPI-3 değerlendirmesinde de kullanılmıştır. Dolayısıyla `2021–2025` yepyeni bir **2025 sonrası prospektif holdout değildir**; gerçek prospektif doğrulama `2026+` yeni gözlemleriyle yapılacaktır.

---

## 3. Rolling-Origin Backtesting (`2016..2020`, 5 Genişleyen Başlangıç)

| Ürün & Vade | Başlangıç Yılı | Eğitim Sonu | Değerlendirme Penceresi | Embargo (Ay) | Panel Ridge RMSE | Persistence RMSE | Persistence Geçildi |
| --- | :-: | --- | --- | :-: | ---: | ---: | :---: |
| `SPI-3 L1` | 2016 | `2015-12` | `2016-03..2017-02` | 2 | **0,8108** | 0,9546 | **PASS** |
| `SPI-3 L1` | 2017 | `2016-12` | `2017-03..2018-02` | 2 | **0,7386** | 0,8616 | **PASS** |
| `SPI-3 L1` | 2018 | `2017-12` | `2018-03..2019-02` | 2 | **0,9415** | 1,0417 | **PASS** |
| `SPI-3 L1` | 2019 | `2018-12` | `2019-03..2020-02` | 2 | **0,7784** | 0,9590 | **PASS** |
| `SPI-3 L1` | 2020 | `2019-12` | `2020-03..2021-02` | 2 | **0,7708** | 0,8194 | **PASS** |
| `SPI-3 L3` | 2016 | `2015-12` | `2016-04..2017-03` | 3 | **0,8398** | 1,2085 | **PASS** |
| `SPI-3 L3` | 2017 | `2016-12` | `2017-04..2018-03` | 3 | **0,8554** | 1,3527 | **PASS** |
| `SPI-3 L3` | 2018 | `2017-12` | `2018-04..2019-03` | 3 | **1,1420** | 1,4730 | **PASS** |
| `SPI-3 L3` | 2019 | `2018-12` | `2019-04..2020-03` | 3 | **1,0478** | 1,7210 | **PASS** |
| `SPI-3 L3` | 2020 | `2019-12` | `2020-04..2021-03` | 3 | **1,1446** | 1,4748 | **PASS** |

**Sonuç:** `10 / 10` genişleyen başlangıç penceresinde Panel Ridge, Persistence referansını tutarlı biçimde geçmiştir.
