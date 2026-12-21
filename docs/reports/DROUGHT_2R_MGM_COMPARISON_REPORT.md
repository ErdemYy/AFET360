# DROUGHT-2R — MGM Resmî Yağış Özetleri ve Çok Kaynaklı Karşılaştırma Raporu

- **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`
- **Kaynaklar:** MGM 2023 Yılı İklim Raporu ve 2024 Yılı Yağış Değerlendirmesi (yayımlanmış resmî özetler; kısıtlı MEVBİS ham gözlemi edinilmedi).

## 1. Yıllık Ulusal Yağış Karşılaştırması (Türkiye Geçerli Kara Alan Ağırlıklı ERA5-Land vs MGM)

| Dönem / Yıl | Eski Hatalı ERA5-Land (mm) | Onarılmış ERA5-Land (mm) | Onarım Farkı (mm) | Onarılmış ERA5-Land Sapma (%) | MGM Resmî (mm) | MGM Sapma (%) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1991–2020 Normal | 702,52 | 702,52 | 0,00 | 0,00% | 573,4 | 0,0% |
| **2022** | 560,26 | **633,30** | +73,04 | **−9,85%** | **503,8** | **−12,1%** |
| **2023** | 416,29 | **800,64** | +384,35 | **+13,97%** | **641,5** | **+11,9%** |
| **2024** | 614,67 | **686,83** | +72,16 | **−2,23%** | **537,2** | **−6,3%** |
| **2025** | 547,74 | **547,74** | 0,00 | **−22,03%** | — | — |

## 2. Bilimsel Teşhis ve Kalan Ürün Metodoloji Farkı
- **Known-Issue Kaynaklı Hata:** 2023'teki eski `416,29 mm` (`−40,7%`) sonucu tamamen ECMWF `DR2_ERA5L_ACCUMULATION_202209_202402` hatasından kaynaklanıyordu. Onarım sonrası 2023 yağışı **`800,64 mm` (`+13,97%`)** olarak MGM'nin **`+11,9%`** normal üstü bulgusuyla işaret ve büyüklük açısından uyumlu hale gelmiştir.
- **Kalan Metodoloji Farkı (Bias Correction Yapılmadı):** ERA5-Land'in 1991–2020 normali (`702,52 mm`), MGM istasyon-interpolasyon normalinden (`573,4 mm`) yüksektir; bu dağlık Türkiye topografyasında yeniden analiz ile istasyon ağı arasındaki bilinen ölçek/temsil farkıdır. ERA5-Land değerleri MGM sayılarına zorla ölçeklenmemiştir.
- **Sınır:** MGM özet raporları tam grid-düzeyi bağımsız doğrulama değildir.

## 3. CHIRPS / GPCC Resmî Arşiv Kontrolü (DROUGHT-2 Mevcut 150 MiB Defteri)
- **DWD GPCC Monitoring V2022 (`opendata.dwd.de`):** Yerel SSL sertifika zinciri hatası (`CERTIFICATE_VERIFY_FAILED`); TLS kapatılmadı → fail-closed **`NOT_ACQUIRED`** (`0 B`).
- **UCSB CHC CHIRPS v2.0 (`data.chc.ucsb.edu`):** `HTTP 429 Too Many Requests` → hız sınırı ihlal edilmedi → fail-closed **`NOT_ACQUIRED`** (`0 B`).
- DROUGHT-2 150 MiB defteri değişmeden korundu (`0 B / 157.286.400 B`).
