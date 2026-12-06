# AFET360 — Kaynak Bazlı Darboğaz Telemetrisi, Transfer ve Disk Bütçesi

**Faz:** `WF-4A-PARALLEL-ACQUISITION-AUDIT`  
**Tarih:** 6 Aralık 2026  
**Kural:** Ölçülmüş gerçek değerler (**[ÖLÇÜLMÜŞ]**) ile tahmini/projeksiyon değerleri (**[TAHMİN]**) kesin olarak ayrılmıştır. Bu denetim fazındaki toplam yeni metadata probu transferi **`65,72 KiB` (`0,064 MiB` ≪ `50 MiB` üst sınır)** olarak gerçekleşmiştir.

---

## 1. Eski Yerel İndirici Neden Yavaştı? (Kaynak Bazlı Gerçek Telemetri)

| Metrik | Open-Meteo ERA5 (`pkg-01a`) | CDS ERA5-Land (`pkg-01b`) | NOAA GFS 0.25° (`pkg-02`) | NASA VNP13A1 NDVI (`pkg-03`) |
| --- | --- | --- | --- | --- |
| **Ölçülen Kaynak** | `era5_checkpoint.json` (37 batch) | `cds_era5_land_monthly_checkpoint.json` (10 ay) | `gfs_production_checkpoint.json` (6 gün) | `vnp13a1_streaming_checkpoint.json` (20 granül) |
| **Sunucu Kuyruk Süresi [ÖLÇÜLMÜŞ]** | ~0 s (HTTP 429 kota penceresi hariç) | **`~1.000 s/ay` (`16,8 dk/ay`, aralık `10,8–24,0 dk`)** — **Ana darboğaz!** | `0 s` (S3 anlık) | `0 s` (LP DAAC HTTPS anlık) |
| **İndirme Hızı / Süresi [ÖLÇÜLMÜŞ]** | `~5–10 s/batch` (`~6,3 MiB` ham JSON) | `< 5 s/ay` (`4,69 MiB/ay`) | **`70,3 s/gün` (`0,195 MiB/s`, aralık `25–124,6 s`)** — **24 seri HTTP RTT darboğazı!** | `~12–15 s/granül` (`58,43 MiB/granül`, ~4–5 MiB/s) |
| **İşleme / Doğrulama Süresi [ÖLÇÜLMÜŞ]** | `< 1 s/batch` | **`0,17–0,46 s/ay`** | `< 1,5 s/gün` (20 disk yaz/sil dahil) | `< 2 s/granül` (HDF5 okuma + 229 hücre) |
| **Ham → İşlenmiş Sıkıştırma Oranı [ÖLÇÜLMÜŞ]** | Ham `~6,3 MiB` → `.json.gz` `~1,07 MiB` (`~5,9:1`) | NetCDF `4,69 MiB/ay` (doğrudan saklanır, `1:1`) | **`82,45 MiB → 38,85 KiB` (`2.173:1`)** | **`1,141 GiB → 91,29 KiB` (`13.106:1`)** |
| **İstek Ek Yükü (Request Overhead)** | Düşük (40 batch) | **Çok yüksek:** 96 ay × 5 seri grup = **480 seri CDS kuyruk döngüsü** | **Çok yüksek:** 990 gün × 24 seri HTTP GET = **23.760 seri istek** | Orta: 240 tam `h20v05` paftası (%98,56'sı Muğla dışı piksel!) |
| **Pik RAM (OS RSS) [ÖLÇÜLMÜŞ]** | `< 150 MiB` | `129,19 MiB` (pilot) | `< 180 MiB` | `< 250 MiB` (tek işçi) |
| **Yeniden Deneme Maliyeti** | Çok düşük (batch başına `~1,1 MiB`) | Düşük (`~1 MiB/grup`, ama kuyruk süresi yüksek) | Orta (`~0,7 MiB/mesaj`) | Yüksek (`58,4 MiB/granül`, AppEEARS ile `< 1 MiB`) |

---

## 2. Paket Bazında Kalan Transfer, Disk ve Süre Bütçesi (`pkg-01` .. `pkg-03`)

*(VIIRS `pkg-04..pkg-31` Google Colab üzerinde kullanıcı yönetimindedir; bu tabloda yerelle çakıştırılmamıştır.)*

| Paket / Alt İş | Kalan Birim | Kalan Ağ Transferi [TAHMİN] | Paket Üst Sınırı (Cap) | Kalan Kalıcı Yerel Disk [TAHMİN] | Pik Geçici Disk [TAHMİN] | Eski Seri Süre [TAHMİN] | Optimize Süre [TAHMİN] |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **`pkg-01a` Open-Meteo ERA5** | **`0` batch (TAMAMLANDI `40/40`)** | **`0 GiB`** | Kota içi | `0 MiB` ek (`175,4 MiB` toplam) | `0 MiB` | — | **TAMAMLANDI (`130,9 s`)** |
| **`pkg-01b` CDS ERA5-Land** | **`85` ay** (`59` birincil 2021–2025 + `26` 2018–2020; `11/96` tamam) | **`~0,39 GiB`** (`~399 MiB`) | `1,00 GiB` | `~399 MiB` | `< 15 MiB` | `~23,8 sa` | **`~6–8 sa`** (3 işçi canlı aktif) |
| **`pkg-02` NOAA GFS 0.25° (G1)** | **`981` gün** (`9/990` tamam) | **`~13,16 GiB`** | `16,00 GiB` (yeni) / `20,00 GiB` (paket) | **`~6,4 MiB`** | **`0 MiB`** (`/vsimem/`) | `~19,1 sa` | **`~4–7 sa`** (6 işçi `/vsimem/` canlı aktif) |
| **`pkg-03` NASA VNP13A1 NDVI** | **`220` granül (`BLOCKED`: AppEEARS auth)** | **`~0,05–0,15 GiB`** *(AppEEARS)* / `~12,56 GiB` *(fallback onay bekler)* | `512 MiB` (AppEEARS) / `15,00 GiB` (paket) | **`~1,1 MiB`** | `< 150 MiB` | — | **Kullanıcı auth/fallback kararı bekler** |
| **TOPLAM (`pkg-01..pkg-03`)** | — | **`~13,7 GiB`** *(AppEEARS ile)* / `~26,2 GiB` *(streaming ile)* | `36,00 GiB` | **`~0,42 GiB` (`~422 MiB`)** | `< 200 MiB` | **`~44–45 sa`** | **`~7–9 sa` duvar saati** *(paralel)* / `~10–14 sa` *(sıralı)* |

---

## 3. Yerel Sistem Kaynak Uygunluğu (6 Aralık 2026 Ölçümü)

- **Disk (`C:`):** `153,53 GiB` boş alan mevcuttur. Kalan tüm `pkg-01..pkg-03` kalıcı çıktıları toplam **`~0,42 GiB`** (%0,27 boş disk) gerektirir → **Disk tükenme riski YOKTUR.**
- **RAM (`15,25 GiB` toplam / `1,75 GiB` anlık boş):** Boş bellek şu anda dardır. Bu nedenle:
  - Aynı anda yalnızca hafif I/O işleri (ör. CDS `~130 MiB` RSS + GFS `/vsimem/` `~180 MiB` RSS) çalıştırılmalıdır.
  - Çoklu ağır HDF5/NetCDF eşzamanlı decode yapılmamalı, büyük RAM gerektiren tarayıcı/uygulama yükü varken işçi sayısı düşük tutulmalıdır.
- **Mevcut Yerel Depolama Özeti:** `.local/research/wildfire/` = `576,87 MiB`; `.local/terrain/` = `351,23 MiB`; `raw/streaming_temp/` = `0 B`.

---

## 4. Veri Hakları ve Paylaşım Sınırları

- Ham bilimsel veri setleri, `.env`, `.cdsapirc`, token'lar, yerel checkpoint'ler ve `.local/` içeriği **asla Git'e veya Graphify'a eklenmez**.
- Lisans uyumu korunur: NASA EOSDIS Açık Veri (FIRMS, VIIRS, VNP13A1), Copernicus Products Licence / `CC BY 4.0` (CDS ERA5-Land, EFFIS, Copernicus DEM), `CC BY 4.0` (Open-Meteo, ESA WorldCover 2021), US Public Domain (NOAA GFS AWS Open Data).
- Yeni önerilen erişim yöntemleri (CDS sınırlı paralellik, NOAA AWS S3 eşzamanlı `.idx` byte-range, NASA AppEEARS resmî API) ilgili sağlayıcıların resmî kullanım şartlarına uygundur.
