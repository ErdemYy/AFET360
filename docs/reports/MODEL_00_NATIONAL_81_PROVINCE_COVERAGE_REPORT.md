# AFET360 — MODEL-00 Ulusal 81 İl Kapsam Denetim Raporu

**Tarih:** 29 Aralık 2026  
**Referans Geometri:** `TURKEY_PROVINCES_81` (`geoBoundaries ADM1 TUR`, `780.043,45 km²`, `TR-01`..`TR-81`)  
**Tam 648 Satırlık Makine Okunabilir Matris (81 İl × 8 Afet × 7 Kapsam Boyutu):** [`model_00_81_province_coverage.csv`](model_00_81_province_coverage.csv)

> **Temel Bilimsel Kural:** 81 il idari geometrisinin mevcut olması, 81 ilde model geliştirilebildiği anlamına gelmez. Verisi olmayan hiçbir il `ZERO_RISK` (sıfır riskli) olarak sınıflandırılmaz; tüm verisiz bölgeler `UNASSESSED_NO_DATA` veya `INSUFFICIENT_*` olarak işaretlenir.

---

## 1. Sekiz Afette Yedi Kapsam Boyutu Özeti (81 İl Üzerinden)

| Afet | 1. Coğrafi Referans | 2. Gerçek Tarihsel Olay | 3. Fiziksel Değişken | 4. Yüksek Çöz. Arazi (30m) | 5. Gerçek Eğitim Örneği | 6. Bağımsız Doğrulama | 7. Canlı Veri (LIVE-1/2) |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **1. Deprem** | **81 / 81** | **81 / 81** *(7 Ege yoğun, 74 açık katalog)* | **7 / 81** *(ESHM20+fay)* + 74 kısmi fay | **1 / 81** *(Muğla; Vs30 yok)* | **7 / 81** *(Ege artçı dizileri)* | **7 / 81** *(kronolojik pilot)* | **81 / 81** *(USGS M≥2.5+)* |
| **2. Sel ve Taşkın** | **81 / 81** *(HydroBASINS L6)* | **2 / 81** *(CEMS; 61 DFO kilitli)* | **0 / 81** *(debi/akım yok)* | **2 / 81** *(Muğla, Rize pilot)* | **0 / 81** *(0 negatif)* | **0 / 81** | **0 / 81** *(DSİ/GloFAS kilitli)* |
| **3. Heyelan** | **81 / 81** | **5 / 81** *(Doğu Karadeniz Zenodo)* | **5 / 81** *(EBS pilot + 5 epizot)* | **1 / 81** *(Rize yamaç birimleri)* | **5 / 81** *(PU pilot; 0 negatif)* | **5 / 81** *(blok CV beklemede)* | **0 / 81** *(statik)* |
| **4. Meteoroloji** | **81 / 81** | **0 / 81** *(olay tablosu yok; MGM toplu)* | **54–78 / 81** *(GHCN/ISD meta; 0/81 35y ERA5)* | **0 / 81** *(ulusal DEM yok)* | **5 / 81** *(16g GFS / 8g GEFS pilot)* | **5 / 81** *(7 ISD istasyonu)* | **5 / 81** *(Open-Meteo 5 nokta)* |
| **5. Kuraklık** | **81 / 81** *(ERA5-Land `0,10°`)* | **81 / 81** *(444 ay SPI/SPEI/SSMI/SRI)* | **81 / 81** *(8.258 hücre, %98,94)* + 3 MODIS | Uygulanamaz (`0,10°` grid) | **81 / 81** *(indeks serisi; C3S yok)* | **81 / 81** *(2021–25; TÜİK il yok)* | **0 / 81** *(aylık çevrimdışı)* |
| **6. Çığ** | **81 / 81** | **6 / 81** *(11 olay, 0/11 eğitilebilir)* | **6 / 81** *(ERA5-L 3 epizot, 36 S2)* | **6 / 81** *(%14,48; %85,52 UNASSESSED)* | **0 / 81** *(0/11 aday, 0 negatif)* | **0 / 81** *(0 gözlenmiş iz)* | **0 / 81** *(MGM/AFAD kilitli)* |
| **7. Tsunami** | **28 / 28 kıyı** *(53 iç: N/A)* | **28 / 28 kıyı** *(273 olay, 298 TR run-up)* | **28 / 28 kıyı** *(GEBCO/EMODnet; datum yok)* | **28 / 28 kıyı** *(51 DSM; LiDAR DTM yok)* | **28 / 28 kıyı** *(analitik/LSWE 5 pilot)* | **3 / 28 kıyı** *(2020 Samos n=3)* | **2 / 28 kıyı** *(bodr, sino; 60 kat.)* |
| **8. Orman Yangını** | **81 / 81** | **1 / 81** *(Muğla 8.189 VIIRS çifti)* | **1 / 81** *(Muğla; WF-R2 beklemede)* | **1 / 81** *(Muğla 30m COG)* | **0 / 81** *(Muğla `PENDING_WF_R2`)* | **0 / 81** *(Muğla `PENDING_WF_R2`)* | **0 / 81** *(FIRMS `MAP_KEY` kilitli)* |

---

## 2. Pilot Bölgelerin Ulusal Kapsamdan Kesin Ayrımı

Aşağıdaki pilot bölgeler **asla ulusal kapsam olarak sunulamaz**:
- **Muğla (`TR-48`):** Orman Yangını `8.189` VIIRS çifti (`229`/`813` hücre), 30 m Copernicus DEM COG, Deprem yoğun düşük-magnitüd kataloğu ve Tsunami `bodr` mareograf pilotu.
- **Doğu Karadeniz / Rize (`TR-53`, kısmi `TR-08, 28, 52, 61`):** Heyelan `1.211` Zenodo izi, Rize `2.332,77 km²` yamaç birimleri (`EPSG:32637`) ve 5 yağış epizotu.
- **6 Dağlık Çığ Pilotu (`TR-04 Ağrı`, `TR-13 Bitlis`, `TR-25 Erzurum`, `TR-30 Hakkâri`, `TR-53 Rize`, `TR-65 Van`):** Türkiye yüzölçümünün yalnızca **%14,48**'i tam fiziksel desteklidir; kalan **%85,52** `DATA_INSUFFICIENT_UNASSESSED`'tir.
- **5 Meteoroloji Canlı Pilot Noktası (`TR-06 Ankara`, `TR-25 Erzurum`, `TR-34 İstanbul`, `TR-35 İzmir`, `TR-48 Muğla`):** Open-Meteo ayrık koordinatlarıdır; ulusal grid değildir.
- **3–5 Kuraklık MODIS Tarım Pilotu (`TR-01 Adana/Çukurova`, `TR-42 Konya`, `TR-63 Şanlıurfa/Harran`):** Uydu bitki stresi yalnızca bu havzalardadır; buna karşılık ERA5-Land `0,10°` SPI/SPEI/SSMI/SRI V2/V3 gerçek anlamda **81/81 il (%98,94 kara alanı)** kapsamındadır.
- **28 Kıyı İli (`TSUNAMI-1R GEOMETRICALLY_RECONCILED_EXACT_MATCH`):** `01, 07, 08, 09, 10, 16, 17, 22, 28, 31, 33, 34, 35, 37, 39, 41, 48, 52, 53, 54, 55, 57, 59, 61, 67, 74, 77, 81`. Kalan 53 iç il tsunami için `INLAND_NOT_APPLICABLE` olarak ayrılmıştır.

---

## 3. Ulusal Kapsam Boşluğu Sonucu

Bugün itibarıyla **81 ilin tamamında araştırma modeli eğitimine hazır tek afet modülü Kuraklık (`DR-P1`)**'tır. Deprem (`EQ-P1`) ulusal açık katalog analizine uygundur ancak yerel AFAD/KOERI homojenizasyonu eksiktir. Diğer 6 afette ulusal modelleme için ortak ERA5 günlük, ulusal DEM ve lisanslı ulusal olay envanterlerinin tamamlanması zorunludur.
