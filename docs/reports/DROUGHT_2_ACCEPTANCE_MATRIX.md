# DROUGHT-2 — Kabul Matrisi

Genel statü: `REVIEW_REQUIRED_WITH_LIMITATIONS`. Kullanıcı onayı olmadan `ACCEPTED/CLOSED/FROZEN` ilan edilmez.

| Kalem | Durum | Kanıt |
| --- | --- | --- |
| DROUGHT-1R (PR #32) | tamamlandı | HEAD `98fd083b…`, CI `50624323206` SUCCESS |
| SPI-1/3/6/9/12/24 motoru | tamamlandı | `meteorological_drought.py`; 18 drought testi geçti |
| Ulusal SPI (8.258 hücre × 6 pencere) | tamamlandı | `DROUGHT_2_SPI_ENGINE_REPORT.md` |
| Ürüne özgü baseline freeze | tamamlandı (yalnız ERA5-Land PRCP) | `DROUGHT_2_BASELINE_FREEZE_REPORT.md` |
| Genel `baseline_frozen` | `false` | DB CHECK + API |
| Leakage ayrımı (`IN_SAMPLE`/`OUT_OF_REFERENCE`) | tamamlandı | test + rapor |
| Anomali/açık/yüzdelik | tamamlandı (fonksiyon + ulusal örnek) | testler |
| Epizot motoru | tamamlandı | 8 ulusal SPI-12 epizotu |
| 81 il + 115 HydroBASINS özeti | tamamlandı | 81 il, 115 havza (yerel JSON) |
| `dr_0003_meteorological_drought` | tamamlandı (CI recovery geçti) | GitHub CI `50628199854` SUCCESS |
| 20 yeni API | tamamlandı (toplam 53 GET) | testler (boş DB, 503, 404, sayfalama) |
| 11 DROUGHT-2 raporu + 7 belge güncellemesi | tamamlandı | `docs/reports/DROUGHT_2_*.md` ve `docs/drought/*.md` |
| Harici referans paketle SPI karşılaştırması | **NOT_RUN** | SciPy kurulu değil |
| CHIRPS/GPCC pilot | **NOT_ACQUIRED** | `0 B` |
| MET-5 CDD/CWD sözleşmesi | tamamlandı (WITHHELD kapısı) | test |
| Graphify | **NOT_RUN** | kapsam doğrulanmadı |
| Frontend | `0` değişiklik | — |
| DB'ye gerçek SPI yükleme | yapılmadı | dosya tabanlı çıktı; kalıcı DB'ye yazma yok |

Açık engeller: bağımsız yağış doğrulaması yok; kuyruk belirsizliği ve kırpma; resmî havza geometrisi yok; migration yalnız CI'da doğrulanacak.
