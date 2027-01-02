# AFET360 — MODEL-03C Orman Yangını Doğrulama Protokolü (`WF-P1R`)

- **Tarih:** 1 Ocak 2027 · **Motor:** `scripts/afet360_training/wildfire_p1r.py`

---

## 1. Çok Katmanlı Doğrulama Tasarımı

1. **İç Geliştirme & Kalibrasyon (`TRAIN` içi 5-katlı Olay-Gruplu CV):** Olasılık kalibrasyonu (Platt & Isotonic) yalnızca `TRAIN` içindeki 5-katlı olay-gruplu OOF tahminlerinde fit edilir.
2. **Model, Kalibrasyon & Karar Eşiği Seçimi (`VALIDATION`):** En iyi kalibrasyon yöntemi `VALIDATION` Brier Score ile, `F1` ve `F2` karar eşikleri `select_validation_thresholds` ile yalnızca `VALIDATION` üzerinde seçilir; yanlış alarm yükü (`alert_area_fraction`, `FPR`, `FAR`) ile olay tespit oranı (`event_level_hit_rate`) dengesi raporlanır.
3. **Son Raporlama (`TEST` & `SPATIAL_HOLDOUT`):** Seçilmiş model ve eşikler `TEST` ve `SPATIAL_HOLDOUT` üzerinde yalnızca bir kez değerlendirilir; bootstrap %95 güven aralıkları üretilir.

---

## 2. Önceden İncelenmiş Test Seti Bildirimi

`WF-DATASET-R3` içindeki `TEST` ve `SPATIAL_HOLDOUT` kümeleri daha önce `WF-P1` (`wf-p1-20261230T131038Z-33e26050`) çalışmasında incelenmiştir. Bu nedenle `WF-P1R` sonuçları yeni ve hiç görülmemiş bir bağımsız doğrulama olarak sunulmaz; gerçek bağımsız dış doğrulama için Muğla dışı iller (Antalya, İzmir, Çanakkale, Hatay) ve prospektif yeni sezon verileri gereklidir.
