# AFET360 — AVALANCHE-1 Kontrollü Gerçek Veri Edinimi Raporu (`AVALANCHE_1_ACQUISITION_REPORT`)

**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`  
**TLS Doğrulaması:** Açık (`verify=True`)  
**Arka Plan İndirici:** Kapalı (`background_downloader_active=false`)  

## 1. Bütçe ve Kaynak Muhasebesi

| Kalem | Gerçekleşen | Üst Sınır | Durum |
| --- | --- | --- | --- |
| İlk Smoke Gate (HTTP Range 2×1 MiB) | `2.00 MiB` (`2,097,152 B`) | `<= 20 MiB` | `PASS` |
| Yeni Copernicus DEM GLO-30 (11 pafta) | `401.472 MiB` | `<= 450 MiB` | `PASS` |
| Yeni ESA WorldCover 2021 10 m (3 pafta) | `212.416 MiB` | `<= 250 MiB` | `PASS` |
| Retry / Başarısız Transfer | `0 B` | Bütçeye dahil | `PASS` |
| **Toplam Yeni Dış Transfer** | **`615.888 MiB`** (`645,805,729 B`) | **`<= 700 MiB`** | **`PASS`** |
| Yeniden Kullanılan Yerel Arşivler (8 DEM + 5 WC + geoBoundaries) | `0 B` yeni transfer (`209.51 MiB` yerel DEM) | Sıfır tekrar indirme | `PASS` |
| Yeni Yerel Disk Kullanımı | `804.14 MiB` | `<= 5 GiB` | `PASS` |
| Peak OS RSS (Pencereli 512-satır işleme) | `989.38 MiB` | `<= 2.048 MiB` (`2 GiB`) | `PASS` |

## 2. Yeni Edinilen 11 Copernicus DEM GLO-30 Paftası

| Pafta | Araştırma Bölgesi | Boyut | SHA-256 | Durum |
| --- | --- | --- | --- | --- |
| `N38E042` | Eastern Anatolia — Van/Bahcesaray/Bitlis (Karabet Pass) | `32,761,843` (31.24 MiB) | `74b3fb58327b1956eccde3c0c0fa6ec1a973fdee31535dcc2d08fc4214f700dc` | `VERIFIED_DOWNLOADED` |
| `N38E043` | Eastern Anatolia — Van/Catak/Baskale | `32,342,165` (30.84 MiB) | `dd8d48f8f6122a5d0c9653af1d01a66a49504d1bb19210304b50f2d5ebb8d50c` | `VERIFIED_DOWNLOADED` |
| `N38E041` | Eastern Anatolia — Bitlis/Mus/Bingol | `41,524,621` (39.60 MiB) | `ac9306dde5e72666e75eb0865516de60a769b5a09adb626aa34060726f38063c` | `VERIFIED_DOWNLOADED` |
| `N37E043` | Eastern Anatolia — Hakkari (Cilo/Sat) | `41,888,460` (39.95 MiB) | `f86a3661d4cd25aa972992309e209fdbbf7824d210697cc9d8c6416fc6c13569` | `VERIFIED_DOWNLOADED` |
| `N37E044` | Eastern Anatolia — Hakkari East/Yuksekova | `41,457,633` (39.54 MiB) | `026d1ea35f0ac431bf8501351cd24db1b839bf589136e9d04e5dfca9e6362f0f` | `VERIFIED_DOWNLOADED` |
| `N39E040` | Eastern Anatolia — Bingol/Erzurum/Tunceli | `40,834,348` (38.94 MiB) | `c72e983388122a2a664c34c743b89622188f5d94a91af67c91d3944bc2fed2bf` | `VERIFIED_DOWNLOADED` |
| `N39E041` | Eastern Anatolia — Erzurum/Palandoken/Mus | `39,101,923` (37.29 MiB) | `b06fd84aa5845f56cc54643473ce93628f9fb68fa2f4dea25563037836fb8a52` | `VERIFIED_DOWNLOADED` |
| `N39E042` | Eastern Anatolia — Agri/Mus/Van North | `39,027,818` (37.22 MiB) | `69f20d4f612df15094d182f43c93d0d4b8973511eae7779986c93889cd78ff11` | `VERIFIED_DOWNLOADED` |
| `N40E041` | Eastern Black Sea / Kackars — Erzurum/Rize/Artvin | `41,509,155` (39.59 MiB) | `38031d259371c569e6d2dfb1764017b46b53c2b1c2f418bebedf27748f43de0e` | `VERIFIED_DOWNLOADED` |
| `N41E041` | Eastern Black Sea / Kackars — Rize/Artvin North | `26,220,220` (25.01 MiB) | `ce33e6ee644454773c27c0bfd0e3a9fa81ba90dd0e1aee642e45014fb049e265` | `VERIFIED_DOWNLOADED` |
| `N37E035` | Taurus Mountain Belt — Aladaglar (Nigde/Adana/Kayseri) | `44,305,648` (42.25 MiB) | `75eaf216345f5aafd6ed314d4b6f84a9da78683e8a5185c8fb33265f5a0cf95f` | `VERIFIED_DOWNLOADED` |

## 3. Yeni Edinilen 3 ESA WorldCover 2021 v200 (10 m) Paftası

| Pafta | Kapsam | Boyut | SHA-256 | Durum |
| --- | --- | --- | --- | --- |
| `N36E042` | ESA WorldCover 2021 10m — Hakkari/Van South/Bahcesaray | `92,029,110` (87.77 MiB) | `09abaad9470fb1932b570ac82a463ae54424dcd9e0791073cd56d66ababf41f4` | `VERIFIED_DOWNLOADED` |
| `N39E039` | ESA WorldCover 2021 10m — Erzurum/Bayburt/Rize/Kackars/Bingol | `56,837,246` (54.20 MiB) | `9790bb7a73eb52830f0d3b55f95d9a79febe1256ab04efc6e85d9acdc8f5e162` | `VERIFIED_DOWNLOADED` |
| `N39E042` | ESA WorldCover 2021 10m — Agri/Kars/Artvin/Van North | `73,868,387` (70.45 MiB) | `ad78c75e48831ab17d28b5ca08f2dc1d1ac747f1f0152cb30e8abaa75cdf18a0` | `VERIFIED_DOWNLOADED` |

## 4. Eksik Ulusal DEM Paftaları ve Genişletilmiş Edinim Planı (`1,8 GiB`)

Türkiye ile kesişen `118` paftadan `19`'u (`8` yeniden kullanım + `11` yeni) yerel olarak mevcuttur. Kalan **`99`** pafta (`700 MiB` AV-1 bütçesini aşmamak adına) indirilmemiştir. Ulusal dağ kuşağının tamamı (Batı/Orta Toroslar, Kuzey Anadolu, Munzur/Tunceli, Kars/Ardahan, Uludağ/Ilgaz) için yaklaşık `~45–50` ek pafta (~`1,8 GiB`) ayrı kullanıcı onayı gerektirir.

Eksik pafta listesi (`99` adet): `N35E035, N35E036, N36E030, N36E031, N36E032, N36E033, N36E034, N36E035, N36E036, N36E037, N36E038, N36E039, N36E040, N36E044, N37E026, N37E030, N37E031, N37E032, N37E033, N37E034, N37E036, N37E037, N37E038, N37E039, N37E040, N37E041, N37E042, N38E026, N38E027, N38E028, N38E029, N38E030, N38E031, N38E032, N38E033, N38E034, N38E035, N38E036, N38E037, N38E038, N38E039, N38E040, N38E044, N39E025, N39E026, N39E027, N39E028, N39E029, N39E030, N39E031, N39E032, N39E033, N39E034, N39E035, N39E036, N39E037, N39E038, N39E039, N39E043, N39E044, N40E025, N40E026, N40E027, N40E028, N40E029, N40E030, N40E031, N40E032, N40E033, N40E034, N40E035, N40E036, N40E037, N40E038, N40E039, N40E042, N40E043, N40E044, N41E026, N41E027, N41E028, N41E029, N41E030, N41E031, N41E032, N41E033, N41E034, N41E035, N41E036, N41E037, N41E038, N41E039, N41E042, N41E043, N42E026, N42E027, N42E033, N42E034, N42E035`
