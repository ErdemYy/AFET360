# AFET360 — MET-3 ETCCDI Ekstrem İklim İndeksleri Sicili

**Referans Dönemi:** `1991-01-01` — `2020-12-31` (`10.958` gün, `baseline_frozen=false`).  
**Değerlendirme Dönemi:** `2021-01-01` — `2025-12-31` (`1.826` gün; baseline eşik fitting'ine kesinlikle dahil edilmez).

## 15 Çekirdek ETCCDI / WMO İndeksi
| ID | Kategori | Matematiksel Tanım | Birim | Parite Durumu | Temel Sınırlama |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `TXx` | Sıcaklık | Dönem içi `max(TX)` | `°C` | `ETCCDI_EXACT` | Noktasal istasyon vs `0,25°` hücre ortalaması farkı |
| `TNn` | Sıcaklık | Dönem içi `min(TN)` | `°C` | `ETCCDI_EXACT` | Orografik soğuk hava göllenmesi `0,25°`'de yumuşatılır |
| `FD` | Sıcaklık | `count(TN < 0,0 °C)` (kesin eşitsizlik) | `gün` | `ETCCDI_EXACT` | Doğrudan zemin/ot donu ölçümü değildir |
| `ID` | Sıcaklık | `count(TX < 0,0 °C)` (kesin eşitsizlik) | `gün` | `ETCCDI_EXACT` | İstasyon-model rakım farkına duyarlıdır |
| `TR` | Sıcaklık | `count(TN > 20,0 °C)` (kesin eşitsizlik) | `gün` | `ETCCDI_EXACT` | Kentsel ısı adası `0,25°` ERA5'te zayıf temsil edilir |
| `TX90p` | Sıcaklık | 5-gün merkezli pencereyle `TX > TXin90` yüzdesi | `%` | `ETCCDI_BOOTSTRAP_PARITY` | Baz-içi `1991–2020` için Zhang et al. (2005) bootstrap gerekir |
| `TN10p` | Sıcaklık | 5-gün merkezli pencereyle `TN < TNin10` yüzdesi | `%` | `ETCCDI_BOOTSTRAP_PARITY` | Baz-içi atlama önyargısı bootstrap olmadan tam eşit değildir |
| `WSDI` | Sıcaklık | Ardışık `>=6` gün `TX > TXin90` toplam günü | `gün` | `AFET360_RESEARCH_VARIANT` | Resmî MGM sıcak hava dalgası uyarısı değildir |
| `CSDI` | Sıcaklık | Ardışık `>=6` gün `TN < TNin10` toplam günü | `gün` | `AFET360_RESEARCH_VARIANT` | Resmî MGM soğuk hava dalgası uyarısı değildir |
| `Rx1day` | Yağış | Dönem içi `max(RR)` | `mm` | `ETCCDI_EXACT` | Konvektif alt-ızgara ekstremleri `0,25°`'de düşük kalır |
| `Rx5day` | Yağış | Gerçek ardışık 5 geçerli takvim günü toplamı maks. | `mm` | `ETCCDI_EXACT` | Doğrudan gözlenmiş taşkın derinliği değildir |
| `R95p` | Yağış | `RR >= 1,0 mm` ve `RR > RRwn95` toplam yağışı | `mm` | `ETCCDI_EXACT` | Gün sayısı değil yağış toplamıdır (`mm`) |
| `R99p` | Yağış | `RR >= 1,0 mm` ve `RR > RRwn99` toplam yağışı | `mm` | `ETCCDI_EXACT` | Kurak iç havzalarda az yağışlı gün üst kuyruk duyarlılığı |
| `CDD` | Yağış | Ardışık `RR < 1,0 mm` maks. gün (eksik gün seriyi keser) | `gün` | `ETCCDI_EXACT` | SPI/SPEI kuraklık endeksi değildir |
| `CWD` | Yağış | Ardışık `RR >= 1,0 mm` maks. gün (eksik gün seriyi keser) | `gün` | `ETCCDI_EXACT` | ERA5 çiseleme yanlılığı CWD'yi hafif şişirebilir |
