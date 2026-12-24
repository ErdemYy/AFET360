# AFET360 — DROUGHT-3 Ulusal Evapotranspirasyon ve 7 İklim Bölgesi Pilot Raporu

**Faz:** DROUGHT-3  
**Tarih:** 2026-12-24  
**Kapsam:** Türkiye geneli `8.258` geçerli kara hücresi, `1989–2025` (444 ay; referans `1991–2020`, değerlendirme `2021–2025`)  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

---

## 1. Ulusal Yıllık Ortalama Buharlaşma Karşılaştırması (1991–2020 Referans)

| Gösterge / Yöntem | Yöntem Kimliği | 1991–2020 Yıllık Ortalama (mm/yıl) | Fiziksel Anlam ve Ayrım |
|---|---|---:|---|
| **FAO-56 Aylık Yaklaşık ET0** | `fao56_pm_monthly_approx_era5l_v1.0` | **757,64** | Referans çim yüzeyi ($\alpha=0,23$, $r_s=70\text{ s/m}$) aylık yaklaşık Penman–Monteith |
| **Thornthwaite (1948) PET** | `thornthwaite_1948_exploratory_v1.0` | **689,06** | Yalnız sıcaklık + gün uzunluğu (keşifsel; rüzgâr/nem/radyasyon yok) |
| **ERA5-Land Sağlayıcı `pev`** | `era5l_provider_open_water_pev_v1.0` | **1.716,67** | Açık su / tava (open-water/pan) potansiyel buharlaşması — **FAO-56 ET0'nun 2,27 katı** |
| **ERA5-Land Gerçek Buharlaşma (`e`)** | ERA5-Land `total_evaporation` | **542,24** | Toprak nemiyle kısıtlı gerçek yüzey buharlaşması (`actual ET <= ET0`) |

> [!IMPORTANT]
> Ulusal ölçekte ERA5-Land `pev` (`1.716,67 mm/yıl`) ile FAO-56 aylık yaklaşık `ET0` (`757,64 mm/yıl`) arasındaki 2,27 katlık fark, ECMWF'nin açık su/tava tanımı ile FAO-56 referans bitki tanımının kesin olarak ayrı tutulması gerektiğini sayısal olarak kanıtlamaktadır.

---

## 2. 7 İklim Bölgesi Pilot Karşılaştırması (1991–2020 Yıllık Ortalamalar, mm/yıl)

| Bölge / Pilot Nokta | Hücre ID (`lat`, `lon`) | Yağış $P$ | FAO-56 Yakl. $ET_0$ | Thornthwaite PET | ERA5-Land `pev` | ERA5-Land Gerçek $E$ |
|---|---|---:|---:|---:|---:|---:|
| **Karadeniz (Rize)** | `era5l_r015_c150` (`41.0, 40.5`) | 2.222,8 | 572,3 | 692,5 | 1.173,7 | 818,4 |
| **Marmara (Bursa)** | `era5l_r023_c036` (`40.2, 29.1`) | 1.049,3 | 689,8 | 710,6 | 1.510,0 | 695,8 |
| **Akdeniz (Antalya)** | `era5l_r056_c051` (`36.9, 30.6`) | 1.214,6 | 797,8 | 927,4 | 2.367,4 | 634,8 |
| **Ege (İzmir)** | `era5l_r041_c017` (`38.4, 27.2`) | 840,4 | 883,7 | 885,0 | 2.231,9 | 652,6 |
| **Doğu Anadolu (Erzurum)** | `era5l_r026_c158` (`39.9, 41.3`) | 710,0 | 644,4 | 502,8 | 1.430,5 | 484,9 |
| **İç Anadolu (Konya)** | `era5l_r046_c070` (`37.9, 32.5`) | 376,1 | 879,9 | 716,5 | 2.016,5 | 374,0 |
| **Güneydoğu (Şanlıurfa)** | `era5l_r053_c133` (`37.2, 38.8`) | 483,8 | 1.037,8 | 1.038,3 | 1.966,8 | 424,1 |

### Fiziksel Tutarlılık Gözlemleri
- **Yarı-kurak İç Anadolu (Konya):** Gerçek buharlaşma (`374,0 mm`) yıllık yağışla (`376,1 mm`) neredeyse tamamen su-kısıtlı dengede iken, FAO-56 atmosferik su talebi `879,9 mm`, açık su `pev` ise `2.016,5 mm`'dir.
- **Yüksek ve soğuk Doğu Anadolu (Erzurum):** Thornthwaite (`502,8 mm`) yalnızca sıcaklığa baktığı için radyasyon ve rüzgâr etkisini kaçırarak FAO-56'nın (`644,4 mm`) altında kalmaktadır.
- **Nemli Karadeniz (Rize):** Yüksek nem ve bulutluluk nedeniyle FAO-56 (`572,3 mm`) en düşük değerdedir; yağış (`2.222,8 mm`) atmosferik talebin ~3,9 katıdır.
- **Güneydoğu Anadolu (Şanlıurfa):** En yüksek FAO-56 talebi (`1.037,8 mm`) ile en belirgin yapısal su açığı (`D = -554,0 mm/yıl`) gözlenmektedir.

---

## 3. Bilinen Yaklaşıklıklar ve Korumalar

1. Aylık ortalama $u_{10}, v_{10}$ bileşenlerinin vektör normu ($\sqrt{\bar{u}^2 + \bar{v}^2}$), günlük skaler rüzgâr hızlarının ortalamasından küçüktür; bu durum özellikle rüzgâr yönünün sık değiştiği bölgelerde aerodinamik terimi aşağı yönlü etkileyebilir.
2. Aylık ortalama $d_{2m}$'den hesaplanan buhar basıncı ($e_a$) ve aylık ortalama $T_{2m}$'den hesaplanan $e_s$, günlük $T_{\max}/T_{\min}$ ortalamasıyla özdeş değildir.
3. Toprak ısı akısı ($G$) ardışık aylık sıcaklık farkıyla ($0,14 (T_i - T_{i-1})$) hesaplanır; gelecek ay bilgisini kullanan $T_{i+1}$ formülü strict-as-of ihlali yaratacağından tercih edilmemiştir.
