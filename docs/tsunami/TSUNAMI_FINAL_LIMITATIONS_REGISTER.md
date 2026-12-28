# AFET360 — Tsunami Nihai Sınırlamalar Sicili (`TSUNAMI_FINAL_LIMITATIONS_REGISTER.md`)

| ID | Önem | Alan | Sınırlama | Etki |
| --- | --- | --- | --- | --- |
| `TS-LIM-001` | CRITICAL | Dikey Datum | MSL / LAT / EGM2008 / TUDKA-99 dönüşüm grid'i yok | `NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL` |
| `TS-LIM-002` | CRITICAL | Kıyı Topografyası | Copernicus GLO-30 30 m DSM'dir (bina/bitki dahil), bare-earth LiDAR DTM değil | `INUNDATION_MODEL_BLOCKED_INPUTS` |
| `TS-LIM-003` | CRITICAL | Yakın Kıyı Batimetri | GEBCO (~350 m) & EMODnet (~90 m) boğaz ve limanları çözemez | `INSUFFICIENT_NEARSHORE_OR_STRAIT_RESOLUTION` |
| `TS-LIM-004` | CRITICAL | Nonlineer Çözücü | GeoClaw/COMCOT yerel ortamda kurulu değil (`DYNAMIC_SOLVER_NOT_RUN`); 2B LSWE lineerdir | Run-up & overland inundation simüle edilmez (`NULL`) |
| `TS-LIM-005` | CRITICAL | Mareograf & Bülten | HGM TUDES, KOERI-RETMC, AFAD kurumsal kısıtlı; Akdeniz'de 0 DART | Bağımsız dalga doğrulaması eksik; canlı uyarı `CONTRACT_ONLY_NOT_ACTIVE` |
| `TS-LIM-006` | HIGH | Non-Sismik Kaynak | Marmara/Karadeniz/Ege denizaltı heyelanı & volkanik jeoteknik verisi eksik | Fiziksel heyelan büyüklüğü uydurulmadı |
| `TS-LIM-007` | HIGH | Maruziyet & Doluluk | WorldPop 2020 gece yerleşik tahmindir; yaz turizmi & geçici nüfus yok | Can kaybı/hasar/ekonomik kayıp tahmini yasak |
| `TS-LIM-008` | HIGH | ML & Negatif Etiket | `0` doğrulanmış negatif etiket, seyrek enstrümantal arşiv | `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED` |
