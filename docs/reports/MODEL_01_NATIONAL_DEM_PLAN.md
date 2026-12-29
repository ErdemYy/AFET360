# AFET360 — MODEL-01B Ulusal DEM ve Arazi Verisi Envanteri ve Edinim Planı

**Tarih:** 29 Aralık 2026  
**Edinim Statüsü:** **`PLANNED_NOT_STARTED_APPROVAL_REQUIRED`** (`MODEL-01 yeni DEM indirmesi = 0 B`)  
**Politika:** Mevcut worktree'lerdeki hiçbir Copernicus DEM paftası yeniden indirilmez; `1,44 GiB` (`MODEL-00` tahmini `1,5–2,5 GiB`) eksik ulusal GLO-30 edinimi yeni kullanıcı onayı olmadan başlatılmaz.

---

## 1. Tek Ortak Ulusal DEM Envanteri (Gerçek Disk Ölçümü)

`scripts/model01_shared_data_prep.py` ile `geoBoundaries ADM1 TUR` (`81` il) geometrilerinin `1° × 1°` Copernicus DEM pafta ızgarasıyla kesin kesişimi hesaplanmış ve tüm `AFET360*\.local\` dizinlerindeki GeoTIFF dosyaları salt okunur taranmıştır:

| Metrik | Gerçek Ölçülen Değer | Açıklama |
| --- | ---: | --- |
| **Türkiye 81 İl İçin Gerekli Toplam `1°×1°` Pafta** | **`118`** | `geoBoundaries ADM1 TUR` kesin geometrik kesişimi |
| **Diskte Mevcut Benzersiz Ham GLO-30 Paftası** | **`63 / 118` (`%53,39`)** | Yeniden indirilmeyecek (Sel, Heyelan, Çığ, Tsunami, Yangın birleşimi) |
| **Eksik Türkiye `1°×1°` Paftası** | **`55 / 118` (`%46,61`)** | İç Anadolu, Doğu/Güneydoğu ve Trakya kuzey iç paftaları |
| **Tekrarlı (Duplicate) Ham Pafta Kimliği** | **`4` pafta** | Worktree'ler arası kopya yükü: **`120,06 MiB`** (`1.805,45 MiB` toplam vs `1.685,39 MiB` tekil) |
| **Mevcut Türetilmiş Arazi Katmanı** | **`139` dosya (`2.725,18 MiB`)** | Yükseklik, eğim, bakı, eğrilik, TRI, TPI, VRM, openness, Sx, hillshade |
| **DEM Dışı Diğer Bilimsel Rasterlar** | **`1.158` dosya (`720,03 MiB`)** | WorldCover, SoilGrids, ESHM20, MODIS, Sentinel-2, WorldPop (DEM'den ayrı) |

### Worktree Bazında Ham GLO-30 Pafta Dağılımı

| Worktree | Ham GLO-30 Pafta Sayısı | Disk Boyutu (MiB) | Birincil Afet Bağlamı |
| --- | ---: | ---: | --- |
| `AFET360-Tsunami-TS1` | `42` | `991,13` | 28 kıyı ili Copernicus DEM GLO-30 |
| `AFET360-Avalanche-AV1` | `11` | `401,47` | 6 dağlık çığ pilotu öncelikli paftaları |
| `AFET360` | `8` | `209,50` | Muğla (`6` pafta) + Rize pilot paftaları |
| `AFET360-Flood` | `6` | `203,35` | Sel pilot havza paftaları |
| **Toplam (Tekilleştirilmemiş / Tekilleştirilmiş)** | **`67` kopya / `63` benzersiz** | **`1.805,45` / `1.685,39`** | **`4` tekrarlı pafta (`120,06 MiB` fazlalık)** |

---

## 2. 81 İl Gerçek DEM Kapsam Muhasebesi

- **Tam Pafta Kapsamlı İller (`18 / 81`):** Bartın, Burdur, Çanakkale, Düzce, Giresun, Hatay, İstanbul, Kocaeli, Muğla, Muş, Osmaniye, Rize, Sakarya, Sinop, Tekirdağ, Trabzon, Yalova, Zonguldak.
- **Kısmi Pafta Kapsamlı İller (`50 / 81`):** Adana, Afyonkarahisar, Ağrı, Amasya, Ankara, Antalya, Artvin, Aydın, Balıkesir, Batman, Bayburt, Bilecik, Bingöl, Bitlis, Bolu, Bursa, Çankırı, Çorum, Denizli, Diyarbakır, Edirne, Elazığ, Erzincan, Erzurum, Eskişehir, Gaziantep, Gümüşhane, Hakkâri, Isparta, İzmir, Kahramanmaraş, Karabük, Karaman, Kars, Kastamonu, Kayseri, Kırklareli, Kilis, Konya, Manisa, Mersin, Niğde, Ordu, Samsun, Siirt, Sivas, Şırnak, Tokat, Tunceli, Van.
- **Yerel Ham DEM Paftası Bulunmayan İller (`13 / 81`):** Adıyaman, Aksaray, Ardahan, Iğdır, Kırıkkale, Kırşehir, Kütahya, Malatya, Mardin, Nevşehir, Şanlıurfa, Uşak, Yozgat.

---

## 3. Dikey Datum ve DSM / DTM Bilimsel Ayrımı

- **Kaynak Ürün:** Copernicus DEM GLO-30 Public (AWS Open Data, anonim HTTPS, Copernicus Open License, TanDEM-X `2011–2015`).
- **Yüzey Modeli Türü:** **`DSM` (Digital Surface Model)** — bina ve bitki örtüsü üst yüzeyini içerir; **çıplak zemin `DTM` değildir**.
- **Dikey Datum:** **`EGM2008` jeoidi (`EPSG:3855`)**; yatay referans `WGS84` (`EPSG:4326`), türevler projekte metrik sistemde (`UTM` / `EPSG:3035`) hesaplanır.
- **Engellenen Ürünler:** `DSM` ve dikey datum dönüşüm eksikliği nedeniyle **2B kent seli hidrodinamiği (`FL-P3`)** ve **nonlineer kıyı tsunami su basması (`TS-P3`)** için yetersizdir; bu ürünler `PHYSICAL_INPUTS_INSUFFICIENT` statüsünde kalır.

---

## 4. Eksik 55 Pafta İçin Ayrıntılı Ulusal Edinim Paket Planı (Onay Bekler)

Diskteki mevcut `63` ham GLO-30 paftasının ölçülen ortalama boyutu **`26,75 MiB/pafta`** (medyan `32,13 MiB/pafta`) olduğundan, kalan **`55`** paftanın tahmini hacmi:
- **Copernicus DEM GLO-30 (`30 m`, önerilen ulusal çekirdek):** **`~1,44 GiB`** (`1.471,4 MiB`) transfer + türevler (`elevation`, `slope`, `aspect`, `curvature`, `HAND`, `TWI`) için `~3,0 GiB` çalışma alanı (Kaggle CPU önerilir).
- **Copernicus DEM GLO-90 (`90 m`, hafif ulusal tarama alternatifi):** **`~163,5 MiB`** transfer.

| Paket ID | Bölge / Boylam Bandı | Eksik Pafta | Tahmini GLO-30 (MiB) | Pafta Listesi (`1°×1°`) |
| --- | --- | ---: | ---: | --- |
| `DEM-BATCH-1` | Batı-Orta & Trakya (`E026–E031`) | `11` | `294,3` | `N37E031, N38E028..E031, N39E028..E031, N42E026, N42E027` |
| `DEM-BATCH-2` | İç Anadolu (`E032–E035`) | `15` | `401,3` | `N37E032..E034, N38E032..E035, N39E032..E035, N40E032..E035` |
| `DEM-BATCH-3` | Orta-Doğu Anadolu (`E036–E039`) | `15` | `401,3` | `N36E037..E039, N37E037..E039, N38E036..E039, N39E036..E039, N40E036` |
| `DEM-BATCH-4` | Doğu & Güneydoğu (`E040–E044`) | `14` | `374,5` | `N36E040, N36E044, N37E040..E042, N38E040, N38E044, N39E043..E044, N40E042..E044, N41E042..E043` |
| **Toplam** | **Türkiye 81 İl Tamamlama** | **`55`** | **`1.471,4` (`1,44 GiB`)** | **Mevcut `63` pafta `0 B` yeniden kullanım ile korunur** |
