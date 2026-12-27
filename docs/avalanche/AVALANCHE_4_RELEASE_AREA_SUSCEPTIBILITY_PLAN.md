# AFET360 — AVALANCHE-4 Çığ Başlangıç Alanı (PRA) ve Statik Duyarlılık Planı

**Tarih:** 27 Aralık 2026 · **Durum:** **`PLANNED_NOT_STARTED`** (Kullanıcı açık başlangıç onayı olmadan başlatılmaz)

---

## 1. AV-4 İçin Önerilen Fiziksel Başlangıç Alanı (PRA) Yöntemleri

1. **Bühler et al. (2018) / Sykes et al. (2022) Çok Kriterli Bulanık Mantık (Fuzzy Logic) PRA Motoru:**
   - Eğim (`28°–55°`, AV-1R 30 m GLO-30), profil/plan eğrilik, arazi pürüzlülüğü (TRI / VRM), rüzgâr korunaklılığı (Winstral Sx) ve ESA WorldCover 10 m orman örtüsü sönümleme faktörü.
   - Çıktılar kesinlikle **`STATIC_AVALANCHE_SUSCEPTIBILITY`** / **`POTENTIAL_RELEASE_AREA_CANDIDATE`** olarak etiketlenecek; asla aktif çığ olasılığı veya resmî uyarı olarak sunulmayacaktır.
2. **İklimsel Kar Zarfı Maskelemesi (AV-3 Yeniden Kullanımı):**
   - AV-3 1991–2020 ERA5-Land SWE klimatolojisi + Sentinel-2/MODIS yükselti kuşağı kar hattı desteği ile kar almayan dik kayalık yamaçların (düşük irtifa / Akdeniz kıyı falezleri) statik PRA adaylarından ayrıştırılması.
3. **Belirsizlik ve Duyarlılık Analizi:**
   - Eğim alt/üst eşikleri (`25°–60°` geniş vs `28°–55°` standart vs `30°–50°` çekirdek) ve orman örtüsü ağırlıkları için açık duyarlılık matrisi.

## 2. AV-4 İçin Gerekli Ek DEM Kapsamı ve Tahmini Veri Bütçesi

- **Mevcut AV-1R DEM Kapsamı:** `19` Copernicus DEM GLO-30 paftası (`138.738,75 km²`, `%17,79` ulusal alan; Van, Bitlis, Hakkâri, Bayburt, Rize, Erzurum, Aladağlar çekirdeklerini kapsar).
- **AV-4 Önerilen Ek Dağlık DEM Kapsamı:**
  - Doğu Anadolu & Munzur / Bingöl / Tunceli / Ağrı / Kars eksikleri (`~15–20` pafta, ~`550–750 MiB`),
  - Batı/Orta Toroslar & Kaçkar/Gümüşhane/Artvin tamamlaması (`~15–20` pafta, ~`550–750 MiB`),
  - Tam ulusal dağlık genişleme için toplam tahmini yeni dış veri transferi: **`~1,2 – 1,8 GiB`** (ayrı açık kullanıcı bütçe onayı gerektirir; AV-3 aşamasında başlatılmamıştır).
- **Alternatif Düşük Bütçeli Pilot Seçeneği:** Mevcut `19` AV-1R DEM paftası + `6` AV-3 kar pilotu üzerinde **`0 B` ek transferle** ilk PRA prototipi ve hassasiyet analizi yürütülebilir.
