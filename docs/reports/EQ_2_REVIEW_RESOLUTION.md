# AFET360 Deprem Modülü — EQ-2 Bilimsel Review Resolution & Koşullu Kapanış Raporu

**Tarih:** 2026-11-27 · **Branch:** `antigravity/earthquake-eq0-foundation` · **EQ-2 Review Head:** `2cdb4314514535c4cd8031b3b48a537e2d5e45a9`  
**Algoritma:** `eq2.reconcile.v1` (eşikler değiştirilmeden denetlenmiştir) · **Snapshot:** `eq2-aegean-v1` (`cutoff_at = 2026-11-27T16:00:00Z`, `19.582` kayıt, `11.026` canonical olay — yeniden indirme/değişiklik yapılmadı)

---

## 1. İnceleme Bulgusunun Kök Nedeni: 9 Çiftlik Payda Farkı (`230` vs. `221`)

EQ-2 ilk doğrulama raporunda (`2cdb4314`) `230` çapraz sağlayıcı referans çifti bildirilmiş, ancak `TP=200 + FP=0 + FN=1 + TN=0 + Ambiguous=20 = 221` toplamıyla **9 çift** açıkta kalmıştı.

Yerel `eq2-aegean-v1` snapshot'ı (`provider_records.ndjson`) üzerinde deterministik ve salt-okunur tam denetim yürütüldüğünde **9 çiftin tamamının** şu kök nedenden kaynaklandığı kesin olarak kanıtlanmıştır:
- İlk doğrulama betiği, bağımsız referans etiketlerini üç sınıfa ayırmıştı: `TRUE_MATCH`, `TRUE_DISTINCT` ve gri bölge (`5 < |dt| <= 10 s` veya `20 < dist <= 35 km` ve ajans çapraz kimliği yok) için `ADJUDICATION_UNCERTAIN`.
- Betik önce `AMBIGUOUS_REVIEW_REQUIRED` (`20` çift) olanları ayırmış, kalanlar için yalnızca `gt == "TRUE_MATCH"` veya `gt == "TRUE_DISTINCT"` dallarını saymış; **`decision != AMBIGUOUS_REVIEW_REQUIRED` ve `gt == "ADJUDICATION_UNCERTAIN"`** kesişimindeki **9 çifti** (`3 CONFIRMED_MATCH` + `6 PROBABLE_MATCH`) ikili özet tablosuna yansıtmamıştı.

### Tam 230 Çiftlik Çapraz Muhasebe Tablosu (`Toplam = 230 / 230`)

| `eq2.reconcile.v1` Kararı | `TRUE_MATCH` | `TRUE_DISTINCT` | `ADJUDICATION_UNCERTAIN` (Gri Bölge) | Satır Toplamı |
| --- | ---: | ---: | ---: | ---: |
| `CONFIRMED_MATCH` (Otomatik Birleştirildi) | **200** | **0** | **3** *(önceki raporda eksik)* | **203** |
| `PROBABLE_MATCH` (Fail-Closed, Birleştirilmedi) | **1** | **0** | **6** *(önceki raporda eksik)* | **7** |
| `AMBIGUOUS_REVIEW_REQUIRED` (İnceleme Kuyruğu) | **14** | **4** | **2** | **20** |
| `DISTINCT_EVENT` (Otomatik Ayrı) | **0** | **0** | **0** | **0** |
| **Sütun Toplamı** | **215** | **4** | **11** | **230** |

### Önceki Raporda Eksik Kalan 9 Çiftin Tam Dökümü

| # | Pencere | Çift | Algoritma Kararı | `dt (s)` | `dist (km)` | `dM` | Skor |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: |
| 1 | `2020_samos_izmir` | `emsc:20201030_0000186 <-> isc:619542265` | `CONFIRMED_MATCH` | 5,196 | 16,301 | 0,20 | 0,7442 |
| 2 | `2020_samos_izmir` | `emsc:20201101_0000180 <-> isc:619516463` | `CONFIRMED_MATCH` | 0,799 | 0,949 | 0,64 | 0,9216 |
| 3 | `2017_bodrum_kos` | `emsc:20170720_0000095 <-> usgs:us20009ynt` | `CONFIRMED_MATCH` | 1,570 | 20,494 | 0,20 | 0,7943 |
| 4 | `2017_bodrum_kos` | `emsc:20170720_0000100 <-> isc:610940558` | `PROBABLE_MATCH` | 0,060 | 4,075 | 0,90 | 0,8931 |
| 5 | `2020_samos_izmir` | `emsc:20201030_0000174 <-> isc:619542243` | `PROBABLE_MATCH` | 6,658 | 22,773 | 0,05 | 0,6752 |
| 6 | `2019_quiet_june` | `isc:615940999 <-> usgs:us70003xg1` | `PROBABLE_MATCH` | 0,040 | 4,413 | 0,93 | 0,8885 |
| 7 | `2020_samos_izmir` | `emsc:20201030_0000174 <-> usgs:us7000cask` | `PROBABLE_MATCH` | 7,346 | 15,504 | 0,20 | 0,7018 |
| 8 | `2017_bodrum_kos` | `emsc:20170721_0000019 <-> isc:617440613` | `PROBABLE_MATCH` | 2,300 | 12,112 | 0,90 | 0,7824 |
| 9 | `2020_samos_izmir` | `emsc:20201030_0000313 <-> isc:619542290` | `PROBABLE_MATCH` | 0,433 | 5,997 | 0,86 | 0,8736 |

- İlk 3 çift (`CONFIRMED_MATCH × ADJUDICATION_UNCERTAIN`), fiziksel olarak güçlü eşleşme adayları olsa da (ör. `0,799 s / 0,95 km`), bağımsız protokolden gri bölgede kaldığı için kesin `TP` sayılmamış; ayrıca en kötü durum duyarlılık analizinde (3'ünün de yanlış birleştirme olduğu varsayımıyla) raporlanmıştır.
- Kalan 6 çift (`PROBABLE_MATCH × ADJUDICATION_UNCERTAIN`) fail-closed politikası gereği otomatik birleştirilmemiştir.

---

## 2. Ayrıştırılmış ve Dürüst Bilimsel Metrikler

| Metrik | Formül / Tanım | Gerçekleşen Değer |
| --- | --- | --- |
| **Classified-only Precision** | `TP / (TP + FP)` (`AMBIGUOUS` ve `UNCERTAIN` hariç) | **1,0000** (`200 / 200`) |
| **Classified-only Recall** | `TP / (TP + FN_classified)` (`AMBIGUOUS` hariç) | **0,9950** (`200 / 201`) |
| **End-to-End Reconciliation Recall** | `TP / Toplam TRUE_MATCH` (`AMBIGUOUS` içindeki `14` ve `PROBABLE` içindeki `1` dahil!) | **0,9302** (`200 / 215`) |
| **Ambiguous Yönlendirme Oranı** | `AMBIGUOUS_REVIEW_REQUIRED / 230` | **%8,70** (`20 / 230`) |
| **Toplam Çekimserlik (Abstention) Oranı** | `(PROBABLE_MATCH + AMBIGUOUS_REVIEW_REQUIRED) / 230` | **%11,74** (`27 / 230`) |
| **Otomatik Kesin Karar Kapsamı (Coverage)** | `(CONFIRMED_MATCH + DISTINCT_EVENT) / 230` | **%88,26** (`203 / 230`) |
| **Specificity (Referans Pencere — `TN=0`)** | 4 referans penceresinde `DISTINCT_EVENT` altında `TN=0` | **Hesaplanamaz / İddia Edilmez** *(aşağıdaki Hard-Negative denetimine bakınız)* |
| **Çift Düzeyi False Merge Rate** | `FP / (TP + FP)` | **0,0000** (`0 / 200`), %95 Wilson CI: `[0,000000, 0,018845]` (üst sınır **%1,88**) |
| **Olay Düzeyi (Cluster-Aware) False Merge CI** | `119` benzersiz onaylı canonical olay (`51` olay çoklu çift üretir) | `0 / 119`, %95 Wilson CI: `[0,000000, 0,031272]` (üst sınır **%3,13**) |
| **En Kötü Durum Duyarlılığı** | `3 CONFIRMED × UNCERTAIN` çiftinin tamamı `FP` sayılırsa | **%1,48** (`3 / 203`), %95 Wilson CI: `[0,005038, 0,042541]` |

---

## 3. Bağımsızlık ve Küme Korelasyonu Denetimi

1. **Adjudication Bağımsızlığı (Kısmi Örtüşme İtirafı):** `215` `TRUE_MATCH` etiketinin yalnızca **5**'i açık ajans çapraz kimliğinden (`CROSS_AGENCY_ID`), **210**'u ise fiziksel eş-konum kuralından (`|dt| <= 5 s`, `dist <= 20 km`, `|dM| <= 0.6`) gelmektedir. Bu kural algoritma skor kodundan ayrı olsa da `eq2.reconcile.v1` eşikleriyle (`6 s / 25 km / 0.6–0.8`) aynı fiziksel gözlemleri paylaşır. Dolayısıyla bu referans doğrulama **yarı-bağımsız (semi-independent)** niteliktedir; tam bağımsız insan/bülten hakemli altın standart değildir.
2. **Aynı Olay & Sekans Korelasyonu:** `200` onaylı eşleşme çifti `119` benzersiz canonical olaydan doğmaktadır (`51` üç-sağlayıcılı olay birden fazla ilişkili çift üretir). Bu nedenle bağımsızlık varsayımı altında hesaplanan çift düzeyi Wilson üst sınırı (`%1,88`) iyimserdir; olay düzeyi üst sınır **`%3,13`** olarak ayrıca raporlanmıştır.
3. **EQ-H1 Durumu:** **`NOT_YET_PROVEN`** (ön destekleyici bulgu; henüz istatistiksel olarak kanıtlanmadı).

---

## 4. Gerçek Veri Üzerinde Hard-Negative (Zor Negatif) Denetimi

`eq2.reconcile.v1` eşikleri değiştirilmeden, gerçek `eq2-aegean-v1` arşivindeki (`19.582` kayıt) zaman ve uzayca birbirine çok yakın ancak fiziksel olarak **farklı** gerçek deprem çiftleri çıkarılarak `_evaluate_pair` ile test edilmiştir:

| Hard-Negative Kategorisi (Gerçek `eq2-aegean-v1` Verisi) | Toplam Çift | `CONFIRMED_MATCH` (`FP`) | `PROBABLE_MATCH` | `AMBIGUOUS_REVIEW_REQUIRED` | `DISTINCT_EVENT` (`TN`) | Yanlış Birleştirmeme (Non-Merge Specificity) | False Merge Rate (%95 Wilson CI) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| **Çapraz-Sağlayıcı Artçı Çiftleri** (`15 < \|dt\| <= 60 s`, `dist <= 60 km`) | **226** | **0** | 0 | 222 | **4** | **%100,00** (`226 / 226`) | `0,0000` (`[0,0000, 0,0167]`) |
| **Çapraz-Sağlayıcı Eşzamanlıya Yakın Uzak Çiftler** (`\|dt\| <= 30 s`, `45 < dist <= 120 km`) | **145** | **0** | 0 | 77 | **68** | **%100,00** (`145 / 145`) | `0,0000` (`[0,0000, 0,0258]`) |
| **Aynı Ajans Farklı Event ID Çiftleri** (`\|dt\| <= 60 s`, `dist <= 80 km`) | **180** | **0** | 0 | 0 | **180** | **%100,00** (`180 / 180`) | `0,0000` (`[0,0000, 0,0209]`) |
| **Birleşik Çapraz-Sağlayıcı Hard-Negative Toplamı** | **371** | **0** | **0** | **299** | **72** | **%100,00** (`371 / 371`) | `0,0000` (`[0,0000, 0,0102]`) |

**Bilimsel Yorum:** Algoritma, gerçek Ege artçı sekanslarındaki `371` zor negatif çapraz-sağlayıcı çiftin hiçbirinde (`0 / 371`) yanlış birleştirme yapmamıştır. Zamanca çok yakın artçı çiftlerinin (`222 / 226`) otomatik `DISTINCT_EVENT` yerine `AMBIGUOUS_REVIEW_REQUIRED` kuyruğuna yönlendirilmesi fail-closed tasarımının beklenen sonucudur ve yüksek inceleme yükü–sıfır yanlış birleştirme ödünleşimini açıkça göstermektedir.

---

## 5. EQ-4 Katalog Tamlığı (`M >= 3.5`) Uyarısı ve Gelecek Düşük Magnitüd Planı

- Mevcut `eq2-aegean-v1` snapshot'ı `2000–cutoff` dönemi için **$M \ge 3.5$**, `1970–1999` dönemi için **$M \ge 5.0$** olarak edinilmiştir ve **27 farklı, homojenleştirilmemiş magnitüd ölçeği** (`ML`, `mb`, `Mw`, `md`, vb.) içerir.
- Bu nedenle `eq2-aegean-v1` üzerinde EQ-4'te yapılacak Gutenberg–Richter ve $M_c$ analizleri **yalnızca $M \ge 3.5$ bölgesel eşiği** için geçerlidir; $M < 3.5$ düşük magnitüd tamlığı (`M_c ≈ 2.0–3.0` kara rejimi) bu snapshot'tan çıkarılamaz.
- `eq2-aegean-v1` snapshot'ı değiştirilmeden korunur. Gelecekte EQ-4 fazı onaylandığında, düşük magnitüd ($M \ge 2.0$) fizibilitesi yalnızca odak alt-bölgesi (`eq-aoi-mugla-offshore-v1`) veya 2010+ yüksek çözünürlüklü alt pencere için ayrı bir bütçelenmiş snapshot olarak değerlendirilecektir.

---

## 6. EQ-2 Koşullu Kapanış Kararı

- 230/230 payda muhasebesi eksiksiz kapatıldı: **EVET**.
- Classified-only, end-to-end recall, abstention, coverage ve cluster-aware CI ayrıştırıldı: **EVET**.
- Gerçek arşiv üzerinde `371` çapraz-sağlayıcı + `180` aynı-ajans hard-negative çifti denetlendi (`0` yanlış birleştirme): **EVET**.
- `eq2.reconcile.v1` eşikleri ve `eq2-aegean-v1` snapshot'ı değiştirilmeden korundu: **EVET**.
- `EQ-H1` dürüst biçimde `NOT_YET_PROVEN` olarak korundu ve EQ-4 `M >= 3.5` uyarısı belgelendi: **EVET**.

**Sonuç:** **EQ-2 -> `ACCEPTED / CLOSED`**. EQ-3 geliştirmesine geçiş koşulu sağlanmıştır.
