# AFET360 Deprem Modülü — Çok Kaynaklı Uzlaştırma Bilimsel Doğrulama Raporu (EQ-2)

**Algoritma:** `eq2.reconcile.v1` · **Snapshot:** `eq2-aegean-v1` (`cutoff_at = 2026-11-27T16:00:00Z`)  
**Review Resolution:** [EQ_2_REVIEW_RESOLUTION.md](../reports/EQ_2_REVIEW_RESOLUTION.md)

---

## 1. Tam Katalog Uzlaştırma Sonuçları (`eq2-aegean-v1`)

| Metrik | Gerçekleşen Değer |
| --- | --- |
| Girdi Sağlayıcı Kaydı | **19.582** (`input_checksum`: `97df34e34ae2ad0e...`) |
| Üretilen Aday Çift (`candidate_pair_count`) | **12.295** |
| `CONFIRMED_MATCH` Çiftleri | **11.231** |
| `PROBABLE_MATCH` (Fail-Closed, Birleştirilmedi) | **616** |
| `AMBIGUOUS_REVIEW_REQUIRED` (İnceleme Kuyruğu) | **387** |
| `DISTINCT_EVENT` Çiftleri | **61** |
| **Canonical Event Sayısı** | **11.026** (5.881 çok kaynaklı, 5.145 tek kaynaklı; Muğla offshore: 2.902) |
| Eşleşen / Eşleşmeyen Sağlayıcı Kaydı | **14.437 / 5.145** |
| `output_checksum` | `a0fdf14d1186c016...` |

---

## 2. Referans Pencere Doğrulaması — Tam 230/230 Payda Muhasebesi

Önceden seçilmiş 4 tarihsel referans penceresi (`439` sağlayıcı kaydı, `230` çapraz sağlayıcı çift):
- **2017 Bodrum–Kos ($M_w$ 6.6) sekansı** (`2017-07-20..2017-07-23`): 166 sağlayıcı kaydı
- **2020 Sisam–İzmir ($M_w$ 7.0) sekansı** (`2020-10-30..2020-11-02`): 205 sağlayıcı kaydı
- **2019 Haziran sakin arka plan penceresi** (`2019-06-01..2019-06-30`): 26 sağlayıcı kaydı
- **2022 Ocak orta yoğunluklu Ege penceresi** (`2022-01-01..2022-01-31`): 42 sağlayıcı kaydı

| `eq2.reconcile.v1` Kararı | `TRUE_MATCH` | `TRUE_DISTINCT` | `ADJUDICATION_UNCERTAIN` | Toplam |
| --- | ---: | ---: | ---: | ---: |
| `CONFIRMED_MATCH` | **200** | **0** | **3** | **203** |
| `PROBABLE_MATCH` (Birleştirilmedi) | **1** | **0** | **6** | **7** |
| `AMBIGUOUS_REVIEW_REQUIRED` | **14** | **4** | **2** | **20** |
| `DISTINCT_EVENT` | **0** | **0** | **0** | **0** |
| **Toplam** | **215** | **4** | **11** | **230** |

### Ayrıştırılmış Performans ve Belirsizlik Metrikleri

| Doğrulama Metriği | Gerçek Referans Sonucu |
| --- | --- |
| **Classified-only Precision** (`TP / (TP + FP)`) | **1,0000** (`200 / 200`) |
| **Classified-only Recall** (`TP / (TP + FN_classified)`) | **0,9950** (`200 / 201`) |
| **End-to-End Reconciliation Recall** (`TP / Toplam TRUE_MATCH`) | **0,9302** (`200 / 215`) |
| **Ambiguous Oranı / Toplam Abstention (`PROBABLE + AMBIGUOUS`)** | **%8,70 (`20/230`) / %11,74 (`27/230`)** |
| **Otomatik Kesin Karar Kapsamı (Coverage)** | **%88,26 (`203/230`)** |
| **Çift Düzeyi False Merge Rate (%95 Wilson CI)** | **0,0000 (`0 / 200`)**, `[0,000000, 0,018845]` (üst sınır **%1,88**) |
| **Olay Düzeyi (Cluster-Aware) False Merge CI (`119` olay)** | `0 / 119`, `[0,000000, 0,031272]` (üst sınır **%3,13**) |
| **En Kötü Durum Duyarlılığı (`3 CONFIRMED × UNCERTAIN` = FP)** | **%1,48 (`3 / 203`)**, `[0,005038, 0,042541]` |
| **EQ-H1 Bilimsel Durumu** | **`NOT_YET_PROVEN`** (ön destekleyici bulgu; henüz kanıtlanmadı) |

---

## 3. Gerçek Arşiv Üzerinde Hard-Negative Denetimi (`eq2-aegean-v1`)

| Hard-Negative Alt Kümesi | Çift Sayısı | `CONFIRMED_MATCH` (`FP`) | `AMBIGUOUS` | `DISTINCT_EVENT` (`TN`) | Non-Merge Specificity | %95 Wilson CI (FMR) |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Çapraz-sağlayıcı artçı çiftleri (`15 < \|dt\| <= 60 s`, `<= 60 km`) | **226** | **0** | 222 | 4 | **%100,0** | `[0,0000, 0,0167]` |
| Çapraz-sağlayıcı uzak çiftler (`\|dt\| <= 30 s`, `45–120 km`) | **145** | **0** | 77 | 68 | **%100,0** | `[0,0000, 0,0258]` |
| Aynı ajans farklı ID çiftleri (`\|dt\| <= 60 s`, `<= 80 km`) | **180** | **0** | 0 | 180 | **%100,0** | `[0,0000, 0,0209]` |
| **Toplam Çapraz-Sağlayıcı Hard-Negative** | **371** | **0** | **299** | **72** | **%100,0** | **`[0,0000, 0,0102]`** |

---

## 4. Dürüst Bilimsel Sınırlamalar

1. **Sıfır gözlenen hata kesin sıfır hata değildir:** Çift düzeyi %95 Wilson üst sınırı **%1,88**, aynı olay korelasyonu hesaba katıldığında olay düzeyi üst sınır **%3,13** olup EQ-H1'in `< %1` hedefinin üzerindedir.
2. **Yarı-bağımsız referans protokolü:** `215` `TRUE_MATCH` etiketinin `5`'i ajans çapraz kimliğinden, `210`'u fiziksel eş-konum kuralından geldiği için tam bağımsız insan/bülten hakemliği yerine geçmez.
3. **Sentetik test ayrımı:** `tests/api/test_earthquake_eq2.py` içindeki sentetik doublet/transitive test sonuçları bu gerçek referans ve hard-negative tablosundan ayrı raporlanır.
4. **EQ-4 tamlık uyarısı:** `eq2-aegean-v1` `2000–cutoff` için $M \ge 3.5$ ve 27 homojenleştirilmemiş magnitüd ölçeği içerdiğinden, $M < 3.5$ yerel tamlık çıkarımları bu snapshot ile yapılamaz.
