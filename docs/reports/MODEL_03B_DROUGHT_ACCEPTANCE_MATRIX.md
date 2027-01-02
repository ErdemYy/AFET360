# AFET360 — MODEL-03B Bilimsel Kabul Matrisi (`DR-P2`)

- **Tarih:** 1 Ocak 2027 · **Run ID:** `dr-p2-national-20270101T131420Z-4c277c3f`

| Kabul Kriteri | Durum | Kanıt |
| --- | :---: | --- |
| Aktif V2/V3 arşivler kullanıldı (Superseded V1 hariç) | **PASS** | `superseded_v1_excluded = true`; tüm aktif SHA-256 doğrulandı |
| 81 İl + 115 Havza alan-ağırlıklı LAEA kapsama | **PASS** | `81/81` il, `115/115` havza (`196/196` pozitif alan, `444` ay) |
| Train-only (`1991–2015`) indeks refit & sızıntı denetimi | **PASS** | `SPI-1/3/6/12` & `SSMI-3` sıfır-sızıntı (`atol=1e-12` test); `SPEI-3`/`SRI-3` overlap açıklandı |
| `embargo >= max(L, k - 1)` zorunluluğu | **PASS** | `28/28` pakette doğrulandı (`SPI-3: 2,2,3,6`; `SPI-6: 5,5,5,6`; `SPI-12: 11`) |
| Rolling-origin backtesting (`2016..2020`) | **PASS** | `10/10` genişleyen başlangıç penceresinde Persistence geçildi |
| Dürüst baseline-beat sınıflandırması | **PASS** | `22/28` `TRAINED_RESEARCH`, `6/28` dürüstçe `BASELINE_NOT_BEATEN` |
| Pickle-free NPZ & reload parity (`<= 1e-6`) | **PASS** | `allow_pickle=false`, `max_abs_diff = 0.0` (`28/28` model) |
| Yerel kaynak tavanları (`<= 2` thread, `<= 2 GiB` RSS) | **PASS** | Peak OS RSS `392,855 MiB`, duvar süresi `144,125 s`, `0 B` yeni indirme |
| Korunan sınırlar & güvenlik | **PASS** | `DR-P1` & ERA5 `run-loop` korundu; `LightGBM` engelli; `NOT_CALIBRATED`; `forecast_active=false`; `official_warning=false` |
| Operasyonel / Kalibre Durum | **NOT_CLAIMED** | `CALIBRATED` ve `PRODUCTION_READY` ilan edilmedi; frontend/API aktivasyonu `0` |
