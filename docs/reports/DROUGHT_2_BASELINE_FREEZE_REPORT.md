# DROUGHT-2 — Kontrollü Baseline Freeze Raporu

Kapsam: yalnız `ERA5_LAND_MONTHLY_PRCP_1991_2020_V1` (araştırma amaçlı). Proje sahibinin verdiği kontrollü izin yalnız bu ürünü kapsar.

| Alan | Değer |
| --- | --- |
| Uygun hücre | 8.258 |
| Hariç hücre | 355 (`MISSING_MONTHS`; kıyı/iç su maskesi) |
| Parametre artifact SHA-256 | `64cb25d7f421ecc3981a1277a85bb8fc4e01e2bfcd48064d2a181b43c618eb0f` |
| Grid parmak izi | `e5a640e5e1ae77e385e4ea8736c7feb2a21c16dfbbd12401cd63638f612b0bda` |
| Ürün `baseline_frozen` | `true` (yalnız bu ürün) |
| Genel sistem `baseline_frozen` | `false` |
| MET-3 günlük ERA5 ile birleştirme | `false` |

Freeze kapsamı dışında: başarısız/yetersiz seriler, diğer ürünler (sıcaklık, ET0, toprak nemi), CHIRPS/GPCC, operasyonel model hazırlığı.

Sınır: 8.258 hücre için donma, hücrelerin 444 ay boyunca tam ve negatif olmayan `tp` içermesi ile Gamma uyumunun tüm 12 takvim ayında yakınsamasına dayanır (`0` başarısız fit). Bu, bilimsel doğrulama değil, QA uygunluğudur; kuyruk belirsizliği ve bağımsız doğrulama eksikliği `DROUGHT_LIMITATIONS_REGISTER.md` kapsamındadır.
