# AFET360 — NASA VNP13A1 v002 NDVI/EVI Kurtarma ve Optimizasyon Planı (`pkg-03`)

**Faz:** `WF-4A-PARALLEL-ACQUISITION-AUDIT`  
**Tarih:** 6 Aralık 2026  
**Durum:** Planlama Tamamlandı — **Üretim Devamı `NOT_STARTED` (Kullanıcı Onayı Bekler)**

---

## 1. Güncel Checkpoint ve Bütünlük Denetimi

- **Checkpoint Dosyası:** `.local/research/wildfire/processed/vegetation/vnp13a1_series/vnp13a1_streaming_checkpoint.json` (`2026-11-26T15:56:08Z`).
- **Tamamlanan:** **`20 / 240` granül** (`VNP13A1.A2020353` .. `VNP13A1.A2021137`, `h20v05` paftası).
- **Bütünlük Denetimi:** 20/20 `_mugla_summary.json.gz` dosyası diskte mevcut ve **20/20 SHA-256 özeti birebir eşleşiyor** (`0` bozuk, `0` mükerrer, `0` eksik).
- **Ölçülmüş Maliyet:** `1,141 GiB` ağ transferi (`58,43 MiB/granül`) → **`91,29 KiB`** kalıcı sıkıştırılmış çıktı (**`13.106:1` sıkıştırma oranı**), `0 B` geçici kalıntı.
- **Kalan Kapsam:** **`220` granül** (`2021-05-25 .. 2025-12-31`).

---

## 2. VNP13A1 v002 Ürün ve Kalite Sözleşmesi (Korunur)

| Parametre | Doğrulanmış Sözleşme |
| --- | --- |
| **Ürün & Koleksiyon** | NASA EOSDIS LP DAAC `VNP13A1`, koleksiyon **`002`** (Concept ID: `C2519127224-LPCLOUD`). |
| **Mekânsal Çözünürlük & Pafta** | `500 m` Sinusoidal (`+proj=sinu +R=6371007.181`), Muğla AOI v1'i tamamen kapsayan tek pafta **`h20v05`** (`2400×2400 = 5.760.000` piksel; Muğla AOI içi yalnızca **`82.703` piksel = `%1,44`**). |
| **Kompozit Aralığı** | 16 günlük kompozit, 8 günde bir kayan seri (`46` granül/yıl, 2021–2025 toplam `240` granül). |
| **Ölçek & Fill Değerleri** | `scale_factor = 0,0001`; geçerli ham aralık `[-10000, +10000]`; **çift fill değeri `(-15000, -13000)`** daima maskelenir. |
| **Resmî v002 Pixel Reliability Rank-Key** | `0=Excellent`, `1=Good`, `2=Acceptable` (**yüksek kaliteli set `{0, 1, 2}`**), `7=Cloud Shadow`, `8=Snow/Ice`, `9=Cloud`, `-4=Water`, `-1=NoData`. *(MODIS 0..3 tablosu kullanılmaz.)* |
| **16-bit VI Quality Bitfield** | `decode_vnp13a1_vi_quality_bits` ile MODLAND, land/water, snow/ice, shadow, mixed/adjacent cloud bitleri ayrı saklanır. |
| **Zamansal Sızıntı & `as-of`** | `composite_start_utc`, `composite_end_utc` ve `publication_evidence = UNKNOWN` ayrı tutulur; **`as_of_eligible = False`**. `composite_end_utc > forecast_issue_time` olan kompozit asla geçmiş özellik olarak kullanılmaz. NDVI/EVI fiziksel yakıt nemi değildir. |

---

## 3. Sunucu Taraflı Subset ve Cloud-Native Erişim Doğrulaması (6 Aralık 2026 Probu)

Tahmin yerine canlı metadata probu (`33,0 KiB` toplam) ile aşağıdaki resmi yetenekler **ampirik olarak doğrulandı**:

| Servis / Yöntem | Prob Sonucu | Doğrulanan Yetenek | Kalan 220 Granül Tahmini Transferi |
| --- | --- | --- | --- |
| **1. NASA AppEEARS Area Request (`appeears.earthdatacloud.nasa.gov`)** | **`HTTP 200` (DOĞRULANDI)** | `VNP13A1.002` için **16 katmanın tamamı** (`500_m_16_days_NDVI`, `EVI`, `pixel_reliability`, `VI_Quality`) kayıtlı. Resmî sunucu tarafı **Muğla AOI poligon kesimi + 4 katman seçimi** destekler! | **`~0,05–0,15 GiB` (`~50–150 MiB`)** — **~%99 transfer tasarrufu!** |
| **2. AWS `us-west-2` S3 Direct Distribution** | **`HTTP 200` (DOĞRULANDI)** | CMR `DirectDistributionInformation`: `s3://lp-prod-protected/VNP13A1.002` (`us-west-2`, geçici S3 kimlik uç noktası). Yalnızca AWS `us-west-2` içindeki istemciler için ücretsiz doğrudan okuma sağlar; yerel PC'den veya GCP Colab'dan doğrudan ücretsiz S3 erişimi yoktur. | Yalnızca AWS `us-west-2` içi |
| **3. NASA Harmony** | `HTTP 200` | Koleksiyon `C2519127224-LPCLOUD` kayıtlı; ancak AppEEARS doğrudan çok yıllı poligon + katman GeoTIFF/NetCDF paketini tek asenkron görevde ürettiğinden AppEEARS daha yalın ve doğrulanmış çözümdür. | — |
| **4. Mevcut Yerel Tam Granül Streaming (`vegetation_aoi.py`)** | Zaten çalışır (`20/240` tamam) | Her seferinde tam `58,43 MiB` `h20v05` HDF5 indirir, Muğla'yı keser, geçici dosyayı siler. | **`~12,56 GiB`** (~45–90 dk, `2` işçiyle ~30–50 dk) |

---

## 4. Önerilen Kurtarma Stratejisi (İki Aşamalı Güvenli Plan)

### Birincil Öneri (Seçenek D — Resmî NASA AppEEARS Sunucu Taraflı Subset, Yerel)
1. **Tek 10-granüllük doğrulama çapraz kontrolü (kullanıcı onayı sonrası):** Mevcut tamamlanmış 20 granülden 1–2 tanesi için AppEEARS GeoTIFF/NetCDF çıktısı, mevcut HDF5 streaming çıktısıyla piksel bazında karşılaştırılır (aynı Sinusoidal projeksiyon, aynı `(-15000, -13000)` fill maskesi, aynı `rank ∈ {0,1,2}` ortalama NDVI/EVI uyumu `Δ < 1e-4` doğrulanır).
2. **Kalan `220` granülün AppEEARS ile çekilmesi:** Yalnızca 4 katman (`500_m_16_days_NDVI`, `500_m_16_days_EVI`, `500_m_16_days_pixel_reliability`, `500_m_16_days_VI_Quality`), Muğla AOI v1 poligonu, native Sinusoidal projeksiyon (yeniden örnekleme yok!).
3. **Çıktı Şeması Uyumu:** Mevcut `vnp13a1_streaming_checkpoint.json` ve `*_mugla_summary.json.gz` şemasına birebir dönüştürülür; mevcut 20 granül asla tekrar indirilmez.
4. **Süre ve Maliyet:** `~50–150 MiB` indirme, `~15–45 dk` toplam süre (AppEEARS sunucu işleme + yerel özetleme), `< 150 MiB` RAM, **`0` VIIRS Colab etkisi**.

### Yedek Plan (AppEEARS Kuyruk/Eşdeğerlik Farkı Çıkarsa)
- Mevcut `vegetation_aoi.py` streaming boru hattı `2` eşzamanlı indirme işçisiyle (veya VIIRS Colab bittikten sonra ayrı bir `AFET360_NDVI_Recovery.ipynb` notebook'unda, tamamen ayrı Drive çıktı klasöründe `AFET360_NDVI_Outputs/`) çalıştırılır.
- **Mevcut VIIRS Colab notebook'una ve çıktı klasörüne asla dokunulmaz.**
- **Kimlik Doğrulama Notu:** Yerel `.env` içindeki `EARTHDATA_TOKEN` JWT süresi geçerlidir (`exp: 2027-01-31`) ve CMR Bearer `HTTP 200` döndürmüştür; AppEEARS/LP DAAC kabulü ilk kontrollü görevde teyit edilecektir.
