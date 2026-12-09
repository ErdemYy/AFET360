# AFET360 — Birincil Çalışma Dönemi (2021–2025) ve CDS Warm-Up Doğrulaması (`WILDFIRE_PRIMARY_PERIOD_VALIDATION`)

- **Tarih:** 9 Aralık 2026
- **İncelenen Donmuş Sözleşmeler (Salt Okunur):** `AFET360-WildfireML/docs/wildfire/{WILDFIRE_SPLIT_PROTOCOL,WILDFIRE_FEATURE_REGISTRY,WILDFIRE_TEMPORAL_ALIGNMENT}.md`, `AFET360-WildfireML/apps/api/afet360_api/wildfire_ml/feature_registry.py`, `docs/research/{WILDFIRE_RESEARCH_PROTOCOL,HYPOTHESES,EXPERIMENT_PROTOCOL}.md`

---

## 1. Birincil Çalışma Dönemi (2021–2025) Veri Envanteri Uyumu

Frozen `WILDFIRE_SPLIT_PROTOCOL.md` belgesindeki kronolojik aday dönem yapısı **`2021–2023` eğitim · `2024` doğrulama · `2025` kör test** (`2021-01-01..2025-12-31`, 5 tam takvim yılı = `1.826` gün) olarak tanımlanmıştır *(aday statüsünde; kesin split onayı WF-4B gerçek veri kapısı açılınca verilir)*.

| Veri Kaynağı | Birincil Dönem Hedefi (`2021–2025`) | Gerçek Yerel Envanter | Uyum Durumu |
| --- | --- | --- | --- |
| **FIRMS VIIRS Standard** | `2021–2025` (artı `2018–2020`) | `2018–2025` (`1.360/1.360` pencere) | **`TAM (%100)`** |
| **Copernicus EFFIS** | `2021–2025` çapraz kontrol | `156/156` Muğla poligonu | **`TAM (%100)`** |
| **Open-Meteo ERA5 (`0,25°`)** | `2021–2025` + en uzun lag `30 gün` (`2020-12`) | `2018–2025` (`40/40` batch, `0` eksik) | **`TAM (%100)`** |
| **CDS ERA5-Land (`0,1°`)** | `2021–2025` (`60/60`) + warm-up `2020-10..12` (`3/3`) | **`60/60` birincil + `3/3` warm-up** + `10` tarihsel (`73/96`) | **`BİRİNCİL + WARM-UP TAM (%100)`** |
| **NOAA GFS 0,25° (Seçenek G1)** | `2021–2025` May–Eki (`920g`) + Şub 15–28 (`70g`) | **`990/990` gün** (`990/990` SHA-256 TAM) | **`SEÇENEK G1 TAM (%100)`** |
| **NASA VNP13A1 v002 NDVI/EVI** | `2021–2025` (`5 × 46 = 230` kompozit) | **`230/230` + `2` pre-2021 sınır kompoziti = `232`** | **`TAM (%100)`** |
| **ESA WorldCover 2021 `v200`** | Statik 2021 (`1.042` hücre) | `1.042/1.042` hücre | **`TAM (%100)`** *(statik proxy sınırıyla)* |
| **Copernicus DEM GLO-30** | Statik DSM (`1.042` hücre) | `1.042/1.042` hücre + `4` COG | **`TAM (%100)`** |
| **VIIRS L2 Swath Coverage** | `2021–2025` May–Eki + Şub kontrol (`8.193` çift) | Yerel `14` pilot çifti · Global Colab `IN_PROGRESS` | **`BLOCKED_VIIRS`** |

---

## 2. CDS ERA5-Land `2020-10..12` Warm-Up Yeterlilik Kanıtı

Frozen `WILDFIRE_FEATURE_REGISTRY` (`wf-4b-prep.features.v1`) içindeki **46 özelliğin tamamının** `required_history_hours` gereksinimleri doğrulanmıştır:

| Özellik / Grup | `required_history_hours` | Gün Karşılığı | `2020-10-01..2020-12-31` (`92 gün / 2.208 saat`) Karşılama |
| --- | ---: | ---: | --- |
| `cds_era5_land_reanalysis` (`era5_land_t2m_mean_24h`, `era5_land_tp_sum_24h`, `era5_land_ssrd_mean_24h`) | **`24 saat`** | `1 gün` | **%100 fazlasıyla karşılanır** (`92×` güvenlik payı) |
| Tüm 46 özellik içindeki **en uzun lag / rolling pencere** (`era5_precip_sum_30d`, `viirs_prev_cluster_count_30d`, `viirs_days_since_last_eligible_obs`) | **`720 saat`** | `30 gün` | **%100 fazlasıyla karşılanır** (`3×` güvenlik payı; ayrıca Open-Meteo ERA5 `2018–2025` eksiksizdir) |
| İleri faz olası FWI / Drought Code (DC) ön-ısınma penceresi | `~1.440–2.160 saat` | `60–90 gün` | **`2020-10..12` (`92 gün`) ile %100 karşılanır** |

**Sonuç:** `2020-10..12` (`3/3` ay = `92` gün = `2.208` saat) warm-up kapsamı, hem mevcut frozen 46-feature sözleşmesindeki en uzun pencereyi (`720 saat` / `30 gün`) hem de olası 90 günlük kuraklık/FWI başlangıç ısınmasını **`2021-01-01T00:00Z`** tarihinden itibaren eksiksiz karşılar.

---

## 3. Kalan 23 Tarihsel CDS Ayının (`2018-10..2020-09`) Statüsü: `OPTIONAL`

- **Neden İsteğe Bağlıdır?**
  1. Birincil modelleme, kronolojik split (`2021–2023 / 2024 / 2025`), VIIRS L2 coverage (`pkg-04..31`), NOAA GFS (`pkg-02`) ve NASA VNP13A1 (`pkg-03`) ürünlerinin tamamı **`2021–2025`** dönemine hizalanmıştır.
  2. `2018–2020` dönemi için VIIRS L2 swath coverage (`pkg-04..31`), NOAA GFS 0,25° ve VNP13A1 üretim paketleri zaten planlanmamıştır; ayrıca ESA WorldCover 2021 (`v200`) `2018–2020` için geriye dönük `as_of` kullanılamaz.
  3. Dolayısıyla `2018-10..2020-09` aralığındaki 23 CDS ayı **birincil 2021–2025 bilimsel deneyleri için gerekli değildir (`OPTIONAL`)** ve otomatik olarak indirilmemiştir.

---

## 4. `2018–2020` Veri Kaynaklarının Bilimsel Rolleri ve H1–H6 Etkisi

### 4.1 `2018–2020` Kaynaklarının Rolleri
- **Open-Meteo ERA5 (`2018–2020` tam):** Uzun dönemli Muğla meteorolojik klimatoloji bağlamı, 2021 başı 30 günlük yağış/toprak nemi ısınması ve açıklayıcı bağlam analizi.
- **FIRMS VIIRS Standard (`2018–2020` tam):** Geçmiş yangın mevsimi aktivite profili ve uzun dönemli sıcak nokta mekânsal yoğunluk referansı *(VIIRS coverage olmadığından negatif etiket üretimi için kullanılmaz)*.
- **CDS ERA5-Land (`2018-01..09`, `2020-02`, `2020-10..12`):** `2020-10..12` zorunlu warm-up; `2020-02` artık yıl `00:00→01:00 UTC` deaccumulation doğrulama kanıtı; `2018-01..09` pilot/tarihsel arşiv.

### 4.2 H1–H6 Hipotez Gereksinimleri Üzerindeki Etki

| Hipotez | Kapsam | Kalan 23 CDS Ayının Etkisi | Güncel Gerçek Engel |
| --- | --- | --- | --- |
| **H1** | Meteoroloji tabanlı modelin 24/48/72s ufuklarda mevsimsel prevalansı PR-AUC/Brier ile aşması | **Etkisiz (0 etki)** — `2021–2025` ERA5 + ERA5-Land + warm-up %100 tam | `BLOCKED_VIIRS` (etiket uygunluğu) |
| **H2** | Arazi (DEM) + arazi örtüsü + bitki örtüsünün (VNP13A1) coğrafi blokta ek katkısı | **Etkisiz (0 etki)** — DEM, WorldCover, VNP13A1 `2021–2025` %100 tam | `BLOCKED_VIIRS` (etiket uygunluğu) |
| **H3** | Olasılık kalibrasyonu (Brier / reliability) ve selective abstention | **Etkisiz (0 etki)** — `2024` kalibrasyon / `2025` test dönemi %100 tam | `BLOCKED_VIIRS` (etiket uygunluğu) |
| **H4** | İleriye dönük tahmin girdileri (NWP) vs retrospektif reanaliz karşılaştırması / dış blok genellemesi | **Etkisiz (0 etki)** — GFS `2021–2025` (`990/990`) ve ERA5/ERA5-Land ortak destek tam | `BLOCKED_VIIRS` + `strict_as_of=0` (yayın kanıtı sınırı belgeli) |
| **H5** | Reanaliz vs `as-of` tahmin kipi farkı (`EXP-007`, `EXP-012`) | **Etkisiz (0 etki)** — `2021–2025` ortak destek tam | `BLOCKED_VIIRS` + `G14_STRICT_AS_OF_PUBLICATION_EVIDENCE` (`strict_as_of=0`) |
| **H6** | Yangın sonrası yağış/havza kaskad tehlikesi (koşullu faz) | **Etkisiz (0 etki)** — WF-4A/4B dışı koşullu kapsam | Faz 4B dışı (planlı koşullu kapsam) |
