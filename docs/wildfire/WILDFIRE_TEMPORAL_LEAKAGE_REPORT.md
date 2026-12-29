# AFET360 — Zamansal Veri Sızıntısı Koruma Raporu (WF-DATASET)

- **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`
- **Uygulama:** `apps/api/afet360_api/wildfire_archive/dataset_pipeline.py::validate_sample_temporal_leakage` ve `apps/api/afet360_api/wildfire_ml/leakage.py`

## 1. Altı Zaman Damgalı Bilgi Kesme Doğrulaması

Her özellik girişi `information_cutoff_time` referansına göre altı zaman ekseninde denetlenir:

1. **`forecast_reference_time`** — Tahmin başlatma zamanı (`<= cutoff`).
2. **`valid_time`** — Reanaliz ve gözlemler için `<= cutoff`; yalnızca operasyonel NWP tahminleri için `> cutoff` olabilir.
3. **`observation_time`** — Gözlem zamanı kesinlikle `<= cutoff`.
4. **`publication_time`** — Veri sağlayıcı yayın zamanı `<= cutoff` (kanıt yoksa `as_of_eligible = false`).
5. **`revision_availability`** — Revizyonun erişilebilir olduğu zaman `<= cutoff`.
6. **`retrieval_time`** — İndirme zamanı asla yayın veya tahmin başlatma zamanı yerine geçmez.

## 2. Zorunlu Bilimsel Korumalar

| Kural Kimliği | Korunan Risk | Uygulama |
| --- | --- | --- |
| `LEAK_FUTURE_OBSERVATION_TIME` | Gelecek gözlemin özelliğe girmesi | `obs_time > cutoff` -> fail-closed ihlal |
| `LEAK_FUTURE_PUBLICATION_TIME` | Yayınlanmamış verinin geçmişte kullanılması | `pub_time > cutoff` -> fail-closed ihlal |
| `LEAK_MONTHLY_BEFORE_MONTH_END` | Aylık kuraklık indikatörünün (SPI/SPEI/SSMI) ay bitmeden bilinmiş varsayılması | `period_end_time > cutoff` -> fail-closed ihlal |
| `LEAK_MONTHLY_MISSING_PERIOD_END` | Aylık veride ay bitiş kanıtı eksikliği | `period_end_time is None` -> fail-closed ihlal |
| `LEAK_REANALYSIS_AS_OPERATIONAL_FORECAST` | Retrospektif ERA5/ERA5-Land reanaliz deneyinin gerçek operasyonel hava tahmini gibi sunulması | `claim_operational_forecast=True` + `RETROSPECTIVE_REANALYSIS` -> ihlal |
| `LEAK_OUTCOME_COVERAGE_IN_FEATURES` | Hedef pencere kapsam/kalite bayraklarının tahmin girdisine sızması | `wildfire_ml/leakage.py` ile engelli |

## 3. Çapraz Afet Kuraklık Verisi Zaman Kuralı

Drought modülündeki (DR-2R..DR-7R) aylık `ERA5-Land` SPI V2, SPEI V2, SSMI V2 ve bileşik kuraklık serileri:
- **Asla** günlük örnek gibi çoğaltılmaz.
- Örneğin `2023-07-15T00:00:00Z` kesme zamanlı bir örnek, yalnızca `2023-06` (bitiş `2023-06-30T23:59:59Z < cutoff`) veya daha önceki tamamlanmış ayları kullanabilir; `2023-07` aylık değeri kullanılamaz.
