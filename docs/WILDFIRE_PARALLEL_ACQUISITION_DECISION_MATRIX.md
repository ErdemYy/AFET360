# AFET360 — Paralel Veri Edinimi Karar Matrisi ve Yürütme Planı

**Faz:** `WF-4A-PARALLEL-ACQUISITION-AUDIT`  
**Tarih:** 6 Aralık 2026  
**Durum:** Öneri & Karar Matrisi (`REVIEW_REQUIRED`) — **Hiçbir yeni büyük indirme kullanıcı onayı olmadan başlatılmayacaktır.**

---

## 1. Yürütme Seçenekleri Değerlendirmesi (A / B / C / D / E)

Seçenekler: **A:** Mevcut PC artımlı yerel edinim · **B:** Ayrı Google Colab notebook · **C:** Resmî Cloud-Native (AWS S3 doğrudan) · **D:** Resmî sunucu taraflı subset · **E:** Hibrit (Yerel + Bulut).

| Kaynak | Seçenek | Kurulum Karmaşıklığı | Beklenen Transfer | Yerel Disk | Kimlik Doğrulama | Bilimsel Doğruluk | Retry / Resume | Maliyet | Paralel Colab Uyumluluğu | Öneri |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Open-Meteo (`pkg-01a`)** | **A (Yerel)** | Çok düşük (hazır) | `~17 MiB` | `~13 MiB` | Yok (ücretsiz) | %100 | Atomik checkpoint | $0 | Tam uyumlu (Colab kullanmaz) | **SEÇİLDİ (A)** |
| **CDS ERA5-Land (`pkg-01b`)** | **A (Yerel, 3–4 işçi)** | Düşük (küçük paralel havuz) | `~401 MiB` | `~401 MiB` | `.cdsapirc` (GEÇERLİ) | %100 | Grup-bazlı checkpoint | $0 | Tam uyumlu (Colab kullanmaz) | **SEÇİLDİ (A)** |
| **CDS ERA5-Land (`pkg-01b`)** | B (Ayrı Colab) | Orta (`.cdsapirc` taşıma) | `~401 MiB` + Drive sync | `~401 MiB` | CDS key (Colab'a kopya riski) | %100 | Orta (Colab timeout) | $0 | **RİSKLİ** (aynı hesapta 2. oturum) | Reddedildi |
| **NOAA GFS (`pkg-02`)** | **A (Yerel, 6–8 işçi + `/vsimem/`)** | Düşük (`ThreadPoolExecutor`) | `~13,20 GiB` | `~6,4 MiB` | Yok (anonim S3) | %100 | Gün-bazlı checkpoint | $0 | **Tam uyumlu** (Colab kullanmaz) | **SEÇİLDİ (A — Birincil)** |
| **NOAA GFS (`pkg-02`)** | B (Ayrı Colab) | Orta (yeni notebook + Drive) | Bulut `13,2 GiB` → PC `6,4 MiB` | `~6,4 MiB` | Yok | %100 | Gün-bazlı | $0 | **RİSKLİ** (VIIRS aktifken açma!) | Yalnızca VIIRS sonrası opsiyonel |
| **NASA VNP13A1 (`pkg-03`)** | **D (Resmî AppEEARS Subset, Yerel)** | Düşük-Orta (API + çapraz test) | **`~50–150 MiB`** | `~1,1 MiB` | `EARTHDATA_TOKEN` (GEÇERLİ) | %100 (çapraz doğrulama sonrası) | Görev-bazlı + checkpoint | $0 | **Tam uyumlu** (Colab kullanmaz) | **SEÇİLDİ (D — Birincil)** |
| **NASA VNP13A1 (`pkg-03`)** | A (Yerel 2-işçi Streaming) | Çok düşük (hazır) | `~12,56 GiB` | `~1,1 MiB` | `EARTHDATA_TOKEN` | %100 | Granül checkpoint | $0 | Tam uyumlu | **Yedek (Fallback)** |
| **NASA VNP13A1 (`pkg-03`)** | C (AWS `us-west-2` S3) | Yüksek (AWS hesabı/EC2) | `us-west-2` içi ücretsiz | `~1,1 MiB` | Earthdata S3 cred | %100 | Granül | EC2 ücreti | Tam uyumlu | Gereksiz (AppEEARS ücretsiz) |
| **Hibrit Genel Plan** | **E (VIIRS Colab + Diğerleri Yerel)** | Düşük | Yerel `~13,7 GiB` + Colab VIIRS | `~0,42 GiB` | Mevcut yerel + Colab ayrı | %100 | Tam izole checkpoint | $0 | **EN GÜVENLİ MİMARİ** | **GENEL MİMARİ (E)** |

---

## 2. İkinci Google Colab Oturumu Risk Analizi (Kritik Uyarı)

Kullanıcının aktif VIIRS üretim işlemi (`pkg-04..pkg-31`, son bildirim `pkg-09, 60 çift`) Google Colab üzerinde devam etmektedir. **Aynı Google hesabında ikinci bir Colab runtime açılmasının güvenli olduğu GARANTİ EDİLEMEZ:**
- Google Colab ücretsiz katmanda genellikle **1 aktif oturum** (bazen kısa süreli 2) izin verir; yeni oturum açmak mevcut VIIRS runtime'ının otomatik sonlandırılmasına (preemption) veya hesap düzeyinde kota kısıtına yol açabilir.
- Aynı Google Drive'a eşzamanlı yoğun yazma Drive API kota sınırlarını tetikleyebilir.
- **Kesin Öneri:** VIIRS Colab işlemi tamamlanana kadar **ikinci bir Colab oturumu açılmamalıdır**. `pkg-01`, `pkg-02` ve `pkg-03` yerel PC'de (toplam `~13,7 GiB` transfer, `~0,42 GiB` disk, `~7–9 sa` duvar saati) VIIRS Colab oturumuna **%0 riskle** tamamlanabilir.

---

## 3. Önerilen En Hızlı Güvenli Öncelik Sırası ve Paralel Çalıştırma

| Sıra | İş | Ortam | Tahmini Süre | Paralel Çalışabilir mi? | Gerekçe |
| :---: | --- | --- | --- | --- | --- |
| **1** | **Open-Meteo ERA5 (`pkg-01a`, kalan 3 batch)** | Yerel PC | **`~1–2 dk`** | Tek başına hemen biter | En hızlı tam kapanış (`40/40`, 2018–2025 %100). |
| **2** | **NASA VNP13A1 NDVI (`pkg-03`, AppEEARS Subset)** | Yerel PC (sunucu taraflı) | **`~15–45 dk`** | **CDS ile paralel çalışabilir** | ~%99 transfer tasarrufu (`~50–150 MiB`), farklı sağlayıcı (NASA LP DAAC). |
| **3** | **CDS ERA5-Land (`pkg-01b`, 3–4 işçi; önce `2018-09` + `2021–2025`, sonra `2018–2020`)** | Yerel PC | **`~6–8 sa`** (`2021–2025`: `~4–5,5 sa`) | **GFS ve NDVI ile paralel çalışabilir** | En uzun kuyruk darboğazı (`~99%` CDS sunucu beklemesi, yerel CPU/ağ tüketimi çok düşük!). |
| **4** | **NOAA GFS 0.25° (`pkg-02`, 6–8 işçi + `/vsimem/`)** | Yerel PC | **`~3–5 sa`** | **CDS ile paralel çalışabilir** | Farklı sağlayıcı (AWS S3 anonim), yerel bant genişliği CDS'yi etkilemez; toplam duvar saati **`~7–9 sa`** olur. |
| **5** | **VIIRS Coverage (`pkg-04..pkg-31`)** | Mevcut Google Colab | Kullanıcı yönetiminde | Arka planda kesintisiz sürer | Hiçbir müdahale yapılmaz. |
| **6** | **Global Bilimsel Arşiv Uzlaştırması (Reconciliation)** | Yerel PC | `~15–30 dk` | Tüm paketler bitince | Colab VIIRS çıktıları + yerel `pkg-01..03` tek manifest ve SHA-256 ile doğrulanır. |

---

## 4. Checkpoint Koruma ve Risk Yönetimi

| Risk | Koruma Önlemi |
| --- | --- |
| **Mükerrer İndirme / Çıktı** | Mevcut doğrulanmış kayıtlar (FIRMS `1.360`, EFFIS `156`, Open-Meteo `37`, CDS `10` ay + `2018-09` `g1..g3`, GFS `6` gün, NDVI `20` granül, WorldCover, DEM) checkpoint SHA-256 kontrolüyle **asla tekrar indirilmez**. |
| **Kesintiye Uğrayan İstek / Kısmi Dosya** | Tüm çıktılar atomik `.tmp → rename` ile yazılır; `2018-09` `g1..g3` gibi kısmi gruplar 5/5 tamamlanmadan `COMPLETED` sayılmaz. |
| **Checkpoint-vs-Summary Drift** | Eski `package_runner_state.json` (stale PID `22680`) temizlenip gerçek checkpoint dosyalarından yeniden senkronize edilir; özet JSON'lar her çalışma sonunda güncellenir. |
| **Kaynak Revizyon Değişikliği** | Her dosya `source_revision_id`, `provenance_record_id` ve SHA-256 ile kaydedilir. |
| **Disk / RAM Tükenmesi** | `153,53 GiB` boş disk fazlasıyla yeterli; `1,75 GiB` boş RAM nedeniyle paralel işçi toplam RSS'i `< 500 MiB` ile sınırlandırılır. |
| **Kimlik Doğrulama Süresi** | `EARTHDATA_TOKEN` `2027-01-31`'e kadar geçerli; CDS API `HTTP 200`. 401/403 hatasında kontrolsüz retry yerine anında güvenli durdurma (fail-fast) uygulanır. |
