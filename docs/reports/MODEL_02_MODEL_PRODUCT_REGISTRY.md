# AFET360 — MODEL-02 Model Ürün Sicili (Model Product Registry)

**Tarih:** 30 Aralık 2026  
**Kaynak Kod:** `scripts/afet360_training/registry.py` (`PRODUCT_REGISTRY`)

| Ürün ID | Afet | Model Türü | Kapsam | Tahmin Ufku | Baseline Adayları | İleri Adaylar | Durum |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `DR-P1` | Kuraklık | `STATISTICAL_BASELINE` | Ulusal (`81` il, `115` havza) | `1/2/3/6` ay | Persistence, Seasonal Climatology, Damped Anomaly | AR/ARIMA, güvenli HistGradientBoosting | `READY_FOR_TRAINING` |
| `WF-P1` | Orman Yangını | `MACHINE_LEARNING` | Muğla Pilotu *(ulusal değil)* | `24` saat günlük aktivite | Climatological Prevalence | Logistic Regression, RF, HistGradientBoosting | Koşullu (Drive SHA-256 gerekli) |
| `EQ-P1_P2` | Deprem | `STATISTICAL_BASELINE` | Ulusal katalog / `15` artçı dizisi | İleri sabit cutoff artçı hızı | Homogeneous Poisson | Omori-Utsu, Zamansal ETAS (`EQ-P5/P6` yasak) | `READY_FOR_TRAINING` |
| `LS-P1` | Heyelan | `MACHINE_LEARNING` (PU) | Rize Pilotu (`1.211` iz) | Statik duyarlılık | Slope-only, Frequency Ratio | PU Logistic Regression, PU RF | `READY_FOR_TRAINING` |
| `TS-P1_P2` | Tsunami | `PHYSICAL_MODEL` | Açık deniz pilotu *(inundation yasak)* | Varış süresi & polarite | Okada analitik kaynak | 2B LSWE açık deniz yayılımı | `READY_FOR_TRAINING` |
| `AV-P1` | Çığ | `PHYSICAL_RULE_BASED` | `6` pilot (`643` PRA) | Statik PRA duyarlılık | Bühler (2018) fuzzy PRA | Parametre duyarlılık gridi | `READY_FOR_TRAINING` |
| `MET-P1` | Meteoroloji | `STATISTICAL_BASELINE` | Ulusal (`105/105` ERA5 sonrası) | `1991–2020` / `2021–2025` | WMO/ETCCDI | GEV/GPD | `NOT_READY` (ERA5 `2/105`) |
| `FL-P1` | Sel ve Taşkın | `STATISTICAL_BASELINE` | Engelli | Engelli | — | — | `OPERATIONAL_BLOCKED` |

Fiziksel (`TS-P1_P2`), kural tabanlı (`AV-P1`) ve istatistiksel (`DR-P1`, `EQ-P1_P2`, `MET-P1`) ürünler hiçbir koşulda makine öğrenmesi eğitimi olarak raporlanmaz.
