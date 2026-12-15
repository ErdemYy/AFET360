# AFET360 — FL-3 Veri Yeterlilik Değerlendirmesi Raporu

**Tarih:** 14 Aralık 2026  
**Ajan:** Google Antigravity  
**Dal / PR:** `antigravity/flood-fl3-analysis-modeling` (taban: FL-2 `cdc9b3e`) · Draft PR #12  
**Çıktı Sınıfı:** `DESCRIPTIVE_SPATIOTEMPORAL_ANALYSIS`  
**Model Kararı:** **`MODEL_NOT_TRAINED`** (`EXPLORATORY_ONLY`)

---

## 1. Önceden Yazılmış Veri Yeterlilik Ölçütleri (Sonradan Değiştirilmedi)

Gerçek FL-2B Türkiye kataloğu (`n = 63` benzersiz kaynak kaydı, `1988–2023`, `61` DFO v0.9.0 + `2` CEMS) aşağıdaki önceden sabitlenmiş kapılara göre değerlendirildi:

| Ölçüt ID | Kriter | Gerekli Eşik | Gerçek Gözlenen Değer | Sonuç |
| --- | --- | --- | --- | --- |
| `FL3-ADEQ-01` | Ulusal denetimli ML için minimum bağımsız kanonik olay | `>= 300` | `63` | **FAIL** |
| `FL3-ADEQ-02` | Doğrulanmış gözlem kapsamı ve gerçek negatif etiket (kayıt yok != taşkın yok) | `> 0` doğrulanmış negatif | `0` (`coverage = UNKNOWN`) | **FAIL** |
| `FL3-ADEQ-03` | Yüksek hassasiyetli iz oranı (`EXACT_POLYGON` / `EXACT_POINT`) | `>= %50` | `%0,0` (`0 / 63`; `61` `BASIN_AREA`, `2` `APPROXIMATE_POINT`) | **FAIL** |
| `FL3-ADEQ-04` | Çok kaynaklı bağımsız doğrulama oranı | `>= %25` | `%0,0` (`0 / 63`; `1` çift `MANUAL_REVIEW`) | **FAIL** |
| `FL3-ADEQ-05` | Olay zamanlarıyla eşleştirilmiş tarihsel hidrometeorolojik değişkenler | `ALIGNED` (ERA5-Land / AGİ / yağış) | `NOT_ACQUIRED` | **FAIL** |

---

## 2. Negatif Etiket Güvenliği Kararı

Tarihsel katalogda bir il, havza veya günde taşkın kaydı bulunmaması o yerde taşkın yaşanmadığını göstermez. Bu nedenle rastgele sentetik negatif örnek üretilmedi ve denetimli ikili sınıflandırma (supervised binary classification) **bilinçli olarak çalıştırılmadı**.


---

> [!IMPORTANT]
> **FL-3R Düzeltme Notu (2026-12-15, Revizyon `FL-3R-v1`):**
> `FL3-ADEQ-01` artık `63` kaynak kaydını `63` doğrulanmış bağımsız olay olarak değil, `AMBIGUOUS (source_records=63, unresolved_manual_review=1, confirmed_independent=UNKNOWN)` olarak raporlar. 5/5 kapı **FAIL** → `MODEL_NOT_TRAINED`. Ayrıntılar: `docs/reports/FL_3R_API_AND_MODEL_READINESS_REPORT.md`.
