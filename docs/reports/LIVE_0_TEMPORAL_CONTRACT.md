# AFET360 — LIVE-0 Zamansal Bilimsel Sözleşme

**Tarih:** 29 Aralık 2026  
**Kaynak Kod:** `apps/api/afet360_api/live/temporal.py` (`TemporalScientificEnvelope`)  
**Test Kapsamı:** `tests/integration/test_live0_foundation.py::test_temporal_scientific_contract_and_anti_leakage`

---

## 1. Sekiz Ayrı Zaman Damgası Zorunluluğu

Her canlı veya tarihsel kayıt aşağıdaki 8 UTC zaman alanını birbirine karıştırmadan ayrı saklar (naive datetime fail-closed `ValueError` ile reddedilir):

1. **`observation_time`:** Fiziksel olayın veya ölçümün gerçekleştiği zaman.
2. **`forecast_reference_time`:** Sayısal hava tahmini (NWP) veya istatistiksel tahmin koşusunun başlatılma (initialization) zamanı.
3. **`valid_time`:** Tahmin veya gözlem penceresinin hedef geçerlilik zamanı.
4. **`publication_time`:** Sağlayıcının kaydı resmen yayımladığı zaman.
5. **`retrieval_time`:** AFET360 istemcisinin veriyi çektiği an (UTC). **Asla** `publication_time` veya `forecast_reference_time` yerine ikame edilmez.
6. **`available_at_time`:** Kaydın dış kullanıcıya erişilebilir olduğunun bağımsız olarak kanıtlandığı en erken zaman.
7. **`information_cutoff`:** Geriye dönük (retrospective) veya as-of değerlendirmesinde bilgi sınırı.
8. **`revision_available_at`:** Bir kaydın sonraki revizyonunun (ör. USGS/AFAD büyüklük veya derinlik güncellemesi) erişilebilir olduğu zaman.

## 2. Sızıntı (Leakage) ve Rol İhlali Korumaları

- **Kanıtsız `as_of_eligible = False`:** `available_at_time` ve `publication_time` birlikte eksikse (`MISSING_PROVENANCE_AVAILABILITY_PROOF`), kayıt as-of uygun sayılamaz (ör. Open-Meteo `forecast_reference_time` sağlamadığında uydurulmaz).
- **Kesim Sonrası Bilgi Sızıntısı:** `available_at_time > information_cutoff` (`AVAILABLE_AFTER_INFORMATION_CUTOFF`) veya `revision_available_at > information_cutoff` (`REVISION_LEAKAGE_AFTER_CUTOFF`) durumlarında `as_of_eligible = False` döner.
- **Reanaliz ≠ Operasyonel Tahmin:** `data_role` değeri `REANALYSIS_HISTORICAL`, `HISTORICAL_OBSERVATION`, `LIVE_EVENT_DETECTION` veya `STATIC_REFERENCE` olan bir kayıt `claimed_as_operational_forecast=True` ile oluşturulursa `TemporalScientificEnvelope.__post_init__` fail-closed `ValueError` fırlatır.
- **Canlı Olay Tespiti ≠ Gelecek Tahmini:** USGS/FIRMS canlı olay tespiti (`LIVE_EVENT_DETECTION`), gelecek deprem veya yangın tahmini değildir (`deterministic_earthquake_prediction=False`, `forecast_active=False`).
