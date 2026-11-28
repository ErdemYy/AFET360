# AFET360 — WF-4D-PREP Karar Eşiği Seçim Politikaları

## 1. Amaç ve Sızıntı Koruması

Olasılıksal yangın tahminlerinin ikili karar/uyarı metriklerine (`precision`, `recall`, `F1`, `F2`, `FPR`, olay düzeyi uyarı) dönüştürülmesi için karar eşiği (`threshold`) seçimi kesin olarak **`EvaluationPartition.THRESHOLD_SELECTION`** (veya ikincil olarak `MODEL_SELECTION_VALIDATION`) bölümü üzerinde gerçekleştirilir (`select_decision_threshold`, `calibration.py`).

- **`HELD_OUT_TEST` koruması:** Test bölümü örnekleri fonksiyona geçirildiğinde `ThresholdLeakageError` fırlatılır.
- **Deterministik aday ızgarası:** Benzersiz gözlenen olasılıklar + standart referans noktaları (`0.05, 0.10, ..., 0.95`) deterministik sırada taranır.
- **Eşitlik bozma (tie-breaker):** Önden kilitli `EvaluationProtocol.threshold_tie_breaker = "HIGHEST_THRESHOLD"` kuralı uygulanır (aynı amaç fonksiyonu değerinde daha az yanlış alarm üreten yüksek eşik tercih edilir).

## 2. Desteklenen Beş Karar Politikası

| Politika | Amaç / Kısıt | Uygulanabilirlik Kuralı |
| --- | --- | --- |
| `FIXED_05` | Sabit $\tau = 0.50$ referans eşiği | Daima `feasible=True` (nadir olaylarda düşük recall uyarısıyla yorumlanır) |
| `MAX_F1` | `THRESHOLD_SELECTION` bölümünde $F_1$ skorunu maksimize eden eşik | Geçerli sınıf varsa `feasible=True` |
| `RECALL_CONSTRAINED` | `recall >= min_recall` (varsayılan `0.60`) kısıtı altında en yüksek `precision` | Kısıt sağlanamazsa `feasible=False`, en yakın fallback dürüstçe `constraint_note` ile raporlanır |
| `PRECISION_CONSTRAINED` | `precision >= min_precision` (varsayılan `0.25`) kısıtı altında en yüksek `recall` | Kısıt sağlanamazsa `feasible=False` + açık gerekçe |
| `COST_SENSITIVE` | Toplam maliyeti $\text{Cost} = c_{\text{FN}} \cdot \mathrm{FN} + c_{\text{FP}} \cdot \mathrm{FP}$ (`fn_to_fp_cost_ratio`, varsayılan `3.0`) minimize eden eşik | Maliyet oranı açıkça `ThresholdSelectionResult` içinde kaydedilir |

## 3. Bilimsel Sınırlar

- Eşik seçimi sonrası kilitlenen politika özeti (`threshold_policy_checksum`) `TestFreezeManifest` içine işlenir; `HELD_OUT_TEST` görüldükten sonra eşik değiştirilirse `TestFreezeViolationError` tetiklenir.
- Bu eşikler **araştırma değerlendirme eşikleridir**; resmî afet alarm eşiği veya saha tahliye kuralı olarak kullanılamaz.
