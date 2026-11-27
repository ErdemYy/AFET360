# AFET360 Deprem Modülü — Çok Kaynaklı Uzlaştırma Bilimsel Doğrulama Raporu (EQ-2)

**Algoritma:** `eq2.reconcile.v1` · **Snapshot:** `eq2-aegean-v1` (`cutoff_at = 2026-11-27T16:00:00Z`)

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

## 2. Bağımsız Referans Doğrulama Sonuçları (Sentetik Testlerden Ayrı)

Algoritmanın kendi `compatibility_score` değerleri kullanılmadan, önceden seçilmiş farklı sismik yoğunluk koşullarını temsil eden **4 tarihsel referans penceresi** üzerinde bağımsız ajans çapraz-kimlik (`ids` / `contributor_id`) ve bağımsız fiziksel/bülten adjudikasyon protokolüyle doğrulama yürütülmüştür:

- **2017 Bodrum–Kos ($M_w$ 6.6) sekansı** (`2017-07-20..2017-07-23`): 166 sağlayıcı kaydı
- **2020 Sisam–İzmir ($M_w$ 7.0) sekansı** (`2020-10-30..2020-11-02`): 205 sağlayıcı kaydı
- **2019 Haziran sakin arka plan penceresi** (`2019-06-01..2019-06-30`): 26 sağlayıcı kaydı
- **2022 Ocak orta yoğunluklu Ege penceresi** (`2022-01-01..2022-01-31`): 42 sağlayıcı kaydı

| Doğrulama Metriği | Gerçek Referans Sonucu |
| --- | --- |
| Referans Sağlayıcı Kaydı / Çapraz Sağlayıcı Çift | **439 / 230** |
| `Confirmed True Match (TP)` | **200** |
| `False Match (FP)` | **0** |
| `Missed Match (FN)` | **1** |
| `True Distinct (TN)` | **0** |
| `Ambiguous Review Routed` | **20** |
| **Precision / Recall / F1** | **1,0000 / 0,9950 / 0,9975** |
| **Gözlenen False Merge Rate** | **0,0000 (0 / 200)** |
| **%95 Wilson Güven Aralığı (False Merge Rate)** | **`[0,000000, 0,018845]` (üst sınır %1,88)** |
| **EQ-H1 Bilimsel Durumu** | **`NOT_YET_PROVEN` (ön destekleyici bulgu; kanıtlanmadı)** |

### Dürüst Bilimsel Yorum
1. Gözlenen yanlış birleştirme sayısı `0 / 200` olsa da, **sıfır gözlenen hata gerçek yanlış birleştirme oranının kesin sıfır olduğu anlamına gelmez**.
2. $N = 200$ doğrulanmış çiftte %95 Wilson güven aralığının üst sınırı **%1,88** olup EQ-H1'in `< %1` hedefinin üzerindedir (0 hatada üst sınırın %1'in altına inmesi için $N \ge 380$ bağımsız hakemli çift gerekir).
3. `tests/api/test_earthquake_eq2.py` içindeki sentetik doublet/transitive test sonuçları bu gerçek referans doğrulama tablosundan ayrı raporlanmıştır.
