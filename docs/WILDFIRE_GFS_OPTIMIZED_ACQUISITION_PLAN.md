# AFET360 — NOAA GFS 0.25° Optimize Edinim Planı (`pkg-02`)

**Faz:** `WF-4A-PARALLEL-ACQUISITION-AUDIT`  
**Tarih:** 6 Aralık 2026  
**Durum:** Planlama Tamamlandı — **Üretim Devamı `NOT_STARTED` (Kullanıcı Onayı Bekler)**

---

## 1. Güncel Checkpoint ve Doğrulama Durumu

- **Checkpoint Dosyası:** `.local/research/wildfire/processed/meteorology/gfs_production/gfs_production_checkpoint.json` (`2026-11-26T15:56:21Z`).
- **Tamamlanan:** **`6 / 990` gün** (`2021-07-01` .. `2021-07-06`, `00Z` koşusu, `f012/f030/f054/f078`).
- **Bütünlük Denetimi:** 6/6 `.jsonl.gz` dosyası (`gfs_mugla_20210701_00z.jsonl.gz` .. `20210706_00z.jsonl.gz`) diskte mevcut ve **6/6 SHA-256 özeti birebir eşleşiyor** (`0` bozuk, `0` mükerrer, `0` eksik lead).
- **Ölçülmüş Maliyet:** `82,45 MiB` ağ transferi (`13,74 MiB/gün`) → **`38,85 KiB`** kalıcı sıkıştırılmış çıktı (**`2.173:1` sıkıştırma oranı**).
- **Kalan Kapsam (Seçenek G1):** **`984` gün** (`2021–2025` Mayıs–Ekim `920` gün + Şubat 15–28 `70` gün − `6` tamamlanan gün). Kalan tahmini transfer: **`~13,20 GiB`** (`<= 20 GiB` paket üst sınırı içinde), kalan kalıcı yerel disk: **`~6,4 MiB`**.

---

## 2. Bilimsel Sözleşme ve Zamansal Bütünlük Kuralları

| Kavram | Sözleşme Tanımı |
| --- | --- |
| **Forecast Initialization Time** | `00:00 UTC` (NOAA GFS `00Z` koşusu). |
| **Candidate Issue Time** | `06:00 UTC` (GFS 00Z çıktılarının S3'te erişilebilir olduğu ~03:47–05:30 UTC sonrası güvenli kesim). |
| **Forecast Lead Time vs Target Horizon** | **Aynı kavram değildir.** `f012/f030/f054/f078` (`init + lead`) sırasıyla `06Z` kesiminden `+6s / +24s / +48s / +72s` valid zamanlarına karşılık gelir; her ikisi de ayrı sütunlarda (`lead_hours`, `horizon_from_06z_issue_hours`, `valid_time_utc`) saklanır. |
| **Zorunlu 5 Değişken** | `TMP` (2 m above ground → `°C`), `RH` (2 m above ground → `%`), `UGRD` / `VGRD` (10 m above ground → `m/s`), `APCP` (surface → `kg/m² ≈ mm`, `accumulation_interval` korunur). |
| **Eksik Tahmin Politikası** | Eksik lead/gün asla sıfırla veya başka günle doldurulmaz; `missing_leads` ve `status = PARTIAL` kaydedilir. |
| **Strict `as-of` Sınırı** | S3 `Last-Modified` arşiv nesnesi zaman damgasıdır, kriptografik operasyonel yayın kanıtı değildir. Bu nedenle **`strict_as_of_eligible = False` (`strict_as_of = 0`)** korunur; retrospektif arşivlenmiş tahmin araştırması ile operasyonel as-of doğrulaması ayrı tutulur. |

---

## 3. Arşiv Erişim Stratejisi ve `.idx` Byte-Range Fizibilitesi

- **Resmî Arşiv:** NOAA Open Data Dissemination AWS S3 (`https://noaa-gfs-bdp-pds.s3.amazonaws.com`, anonim HTTPS, US Public Domain). Phase 4A-R3'te `2021–2025` için `1.826/1.826` gün (`%100`) erişilebilirlik doğrulandı.
- **Byte-Range Retrieval Durumu:** **EVET, UYGULANABİLİR ve `gfs_pilot.py` içinde ZATEN AKTİF.** Tam küresel GFS GRIB2 dosyası ~450–550 MiB/lead (~2,2 GiB/gün) iken `.idx` tabanlı HTTP `Range` istekleri yalnızca 5 hedef mesajı çekerek günlük transferi **`13,74 MiB/gün`** düzeyine (**%99,4 azaltma**) düşürür.
- **`.idx` Byte-Range Doğruluk Koşulları (Korunur):**
  1. `.idx` satırları sırayla ayrıştırılır; her mesajın aralığı `[start_byte, next_start_byte - 1]` (son mesaj `start_byte-`) olarak hesaplanır.
  2. `var` (`TMP`, `RH`, `UGRD`, `VGRD`, `APCP`) ve `level` (`2 m above ground`, `10 m above ground`, `surface`) tam eşleşmesi aranır.
  3. Yanıt HTTP `200`/`206` olmalı ve `b"GRIB"` sihirli başlığı ile başlamalıdır.
  4. GDAL/rasterio decode sırasında Muğla `[27.0..30.0E, 36.0..38.0N]` penceresi okunur, `nodata` maskelenir, birim (`K→°C`) normalize edilir ve mesaj SHA-256'sı kaydedilir.

---

## 4. Eski İndiricinin Neden Yavaş Olduğu ve Hızlandırma Planı

### 4.1 Ölçülmüş Darboğaz
- 6 tamamlanmış günde ölçülen süre: ortalama **`70,3 s/gün`** (aralık `25,0–124,6 s/gün`). `984` kalan gün mevcut seri kodla **`~19,2 saat`** sürer.
- Etkin aktarım hızı yalnızca **`0,195 MiB/s`** (ev/ISP hattının çok altında!).
- **Kök Neden:** `run_noaa_gfs_production_acquisition()` her gün için `4` `.idx` + `20` `Range` = **24 ayrı HTTP GET isteğini tek iş parçacığında tamamen seri** göndermektedir. Türkiye ↔ AWS `us-east-1` arasındaki ~150–250 ms RTT + TCP yavaş başlangıç + her mesaj için diske `tmp_msg` yaz/sil (günde 20 disk I/O) darboğaz yaratmaktadır.

### 4.2 Bilimsel Birebir Eşdeğer Optimizasyonlar
1. **Sınırlı Eşzamanlılık (`6–8` HTTP işçisi, `ThreadPoolExecutor` / `httpx` connection pool):** NOAA AWS S3 public bucket yüksek eşzamanlılığı destekler. 6–8 paralel işçi ile yerel hız **`4×–6×`** artar → kalan 984 gün **`~3–5 saat`**.
2. **GDAL Bellek İçi Okuma (`rasterio.io.MemoryFile` / `/vsimem/`):** Günlük 20 geçici `.grib2` dosyasını diske yazıp silmeyi (`19.680` gereksiz disk işlemi) ortadan kaldırır; SHA-256 bellek içi `hashlib.sha256(msg_bytes)` ile birebir aynı sonucu üretir.
3. **Mevcut 6 Günü Koruma:** `gfs_production_checkpoint.json` içinde `COMPLETED` olan `2021-07-01..06` asla tekrar indirilmez.
4. **Opsiyonel Hız Seçeneği (Colab — Yalnızca VIIRS Bittikten Sonra veya Ayrı Hesap):** AWS `us-east-1`'e yakın bulut ortamında 8 işçiyle `13,20 GiB` transfer **`~25–45 dk`** sürer ve Google Drive/yerel aktarımı yalnızca **`~6,4 MiB`** olur. Ancak mevcut VIIRS Colab oturumunu riske atmamak için **yerel 6–8 işçili çalıştırma birincil öneridir**.
