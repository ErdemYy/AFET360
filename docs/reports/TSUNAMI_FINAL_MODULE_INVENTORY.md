# AFET360 — Tsunami Nihai Backend Bileşen Envanteri (`TSUNAMI_FINAL_MODULE_INVENTORY.md`)

| # | Bileşen | Kod / Migration | Gerçek Durum | Not |
| --- | --- | --- | --- | --- |
| 1 | Bilimsel Taksonomi & Sözleşmeler | `taxonomy.py`, `contracts.py` (`ts_0001`, `ts_0002`) | **DELIVERED** | 26 kavram, 8 ürün sınıfı, 12 alanlı datum kanıtı |
| 2 | Kaynak, Değişken & Yöntem Sicilleri | `source_registry.py`, `variable_registry.py`, `method_registry.py` | **DELIVERED** | 23 fail-closed kaynak, 28 değişken, 13 yöntem |
| 3 | Ulusal Kıyı Coğrafyası & Tamponlar | `coastal_geography.py` (`ts_0003`) | **DELIVERED** | 81 il (`28/53`), 8 sınıf sınır, çoklu-UTM kara/deniz tampon |
| 4 | Batimetri & Kıyı Topografyası | `raster_qa.py`, `acquisition.py` | **DELIVERED_WITH_LIMITATIONS** | GEBCO_2020 + EMODnet 2024 + `51/51` Copernicus DEM DSM; nearshore yetersiz |
| 5 | Dikey Datum Uzlaştırması | `raster_qa.py`, `ts1r_hardening` | **BLOCKED_WITH_LIMITATIONS** | `NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL` |
| 6 | Tarihsel Olaylar & Mareograf | `historical_inventory.py` (`ts_0004`) | **DELIVERED_WITH_LIMITATIONS** | 273 olay, 814 run-up (298 TR), 131 IOC/PSMSL; TUDES/KOERI fail-closed |
| 7 | Sismik & Non-Sismik Kaynaklar | `source_engine.py` (`ts_0005`) | **DELIVERED_WITH_LIMITATIONS** | Okada/Tanioka/Kajiura `5/5` PASS, 90 USGS M>=6; heyelan jeotekniği eksik |
| 8 | Dalga Yayılımı & Seyahat Süresi | `propagation_engine.py` (`ts_0006`) | **DELIVERED_WITH_LIMITATIONS** | 2B LSWE (`7/7` PASS) + 5 GEBCO pilotu; GeoClaw `DYNAMIC_SOLVER_NOT_RUN` |
| 9 | Kıyı Taşkını & Bağlantılı Tarama | `inundation_engine.py` (`ts_0007`) | **BLOCKED_WITH_LIMITATIONS** | Fiziksel taşkın `INUNDATION_MODEL_BLOCKED_INPUTS`; 12 bağlantılı DSM taraması |
| 10 | Kıyı Maruziyeti Araştırması | `exposure_engine.py` (`ts_0008`) | **DELIVERED_WITH_LIMITATIONS** | `NON_SCENARIO` WorldPop 2020 + 3 pilot OSM; can kaybı/hasar = `false` |
| 11 | Canlı İzleme & Erken Uyarı Hazırlığı | `monitoring_readiness.py` (`ts_0009`) | **CONTRACT_ONLY_NOT_ACTIVE** | 6 adaptör, sinyal replay QC, 11 alanlı bülten sözleşmesi, 0 worker |
| 12 | Bilimsel Doğrulama & Belirsizlik | `verification_engine.py` (`ts_0010`) | **DELIVERED_WITH_LIMITATIONS** | 9 sınıf, 11 eksen, 8B ML matrisi (`MODEL_NOT_TRAINED`) |
| 13 | Salt Okunur API & İzole PostGIS | `routes.py`, `tsunami_ts9_final_audit.py` | **DELIVERED** | `56` tablo, `60/60` GET API, `afet360_app` SELECT-only |
