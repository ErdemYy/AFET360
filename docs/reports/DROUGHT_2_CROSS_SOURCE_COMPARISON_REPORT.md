# DROUGHT-2 — Çok Kaynaklı Çapraz Karşılaştırma Raporu (ERA5-Land, CHIRPS, GPCC, GHCN)

- **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`
- **CHIRPS v2.0 Durumu:** `NOT_ACQUIRED` (`0 B`, ERDDAP bağlantı zaman aşımı `WinError 10060`)
- **GPCC v2022 Durumu:** `NOT_ACQUIRED` (`0 B`, OPeNDAP `.das` `HTTP 404`)
- **GHCN-Daily (Yerel Salt Okunur Yeniden Kullanım):** DROUGHT-1'de doğrulanan 59 istasyon (`0/59` strict WMO PRCP baseline; 6 istasyon strict-tam aylık kıyas `r = 0,588..0,924`, bkz. `DROUGHT_1_STATION_GRID_COMPARISON_REPORT.md`)

## 1. CHIRPS / GPCC Pilotu ve Bütçe Korunumu
- Ayrı DROUGHT-2 transfer defteri (`.local/research/drought/dr2/drought2_transfer_ledger.json`): üst sınır `157.286.400 B` (`150 MiB`), smoke kapısı `20 MiB`.
- Gerçek transfer: **`0 B`** (`budget_remaining_bytes = 157.286.400 B`). Bütçeyi doldurmak amacıyla gereksiz veri indirilmedi; DROUGHT-1 (`500 MiB`) ve MET-3 (`1,25 GiB`) defterlerine dokunulmadı.
- Pilot bağlamları (HydroBASINS EU L6 araştırma alt havzaları; resmî SYGM poligonu uydurulmadı): Konya Kapalı, Gediz, Fırat–Dicle, Karadeniz.

## 2. Çok Kaynaklı Kıyaslama Sonucu ve Bilimsel Sınırlamalar
- `compute_comparison_metrics()` (`scripts/drought_dr2_multisource_pilot.py`) bias, MAE, RMSE, Pearson `r`, Spearman `rho` ve kuru ay uyuşmazlığı (`< 10 mm`) hesabını `>= 12` ortak ay şartıyla uygular; ancak CHIRPS ve GPCC `NOT_ACQUIRED` olduğu için bu iki kaynakla sayısal karşılaştırma üretilmemiştir.
- **Bağımsızlık Sınırı:** CHIRPS v2.0, GPCC v2022 ve GHCN-Daily ortak istasyon gözlemleri içerdiğinden gelecekte edinilseler dahi tam bağımsız referans gerçek ("independent ground truth") ilan edilmeyecektir.
- **Sürüm ve Çözünürlük Ayrımı:** CHIRPS sürümleri tek seride birleştirilmez; GPCC v2022 Full Data Monthly `2020-12` sonrası için otomatik var sayılmaz; farklı bir ürünün Gamma parametresi ERA5-Land'a uygulanmaz.
- **MET-5 CDD/CWD Sözleşmesi:** `evaluate_met5_cdd_integration()` günlük strict-tam yıl yetersizse `WITHHELD` döner (`cdd_equals_spi = false`); aylık ERA5-Land verisinden günlük CDD türetilmez.
