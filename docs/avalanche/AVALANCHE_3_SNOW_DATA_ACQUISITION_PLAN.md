# AFET360 — AVALANCHE-3 Kar Örtüsü ve Kar Depolama Veri Edinim Planı (`AVALANCHE_3_SNOW_DATA_ACQUISITION_PLAN`)

**Tarih:** 26 Aralık 2026 · **Durum:** **`PLANNED_NOT_STARTED`** (Kullanıcı açık başlangıç onayı olmadan başlatılmaz)

---

## 1. Kapsam ve Bilimsel Hedef

AV-3 aşamasında Türkiye'nin öncelikli dağlık araştırma kuşaklarında (Doğu Anadolu, Doğu Karadeniz/Kaçkarlar, Toroslar) **kar örtüsü (snow cover), kar hattı yüksekliği ve ıslak kar (wet snow) gözlem altyapısı** oluşturulacaktır. DROUGHT-6R'de halihazırda edinilmiş aylık ERA5-Land `sd`/`sde`/`rsn` arşivi (`0 B` ek transfer) yalnızca makro-klimatolojik bağlam olarak salt okunur yeniden kullanılacak, asla günlük kar paketi stabilitesi yerine kullanılmayacaktır.

## 2. Önerilen Açık Veri Kaynakları ve Lisans Kapısı

| Kaynak | Çözünürlük | Lisans / Erişim | AV-3 Kullanım Rolü |
| --- | --- | --- | --- |
| **MODIS `MOD10A1` / `MYD10A1` v061** (Planetary Computer STAC/SAS COG veya NASA Earthdata) | `500 m`, günlük | NASA Open Data (erişim/token ön doğrulaması gerekir) | Kış sezonu (Kasım–Nisan) bölgesel NDSI kar örtüsü ve kar hattı zaman serisi |
| **Sentinel-2 L2A (NDSI)** (CDSE / Planetary Computer) | `10–20 m`, 5 gün | Copernicus Open Data (`OPEN_VERIFIED`) | Açık hava günlerinde yüksek çözünürlüklü kar hattı ve enkaz doğrulaması |
| **Sentinel-1 C-Band IW GRD SAR** | `10–20 m`, 6–12 gün | Copernicus Open Data (`OPEN_VERIFIED`) | Pilot havzalarda (Van/Bahçesaray, Bayburt/Üzengili, Rize/Kaçkarlar) ıslak kar ve enkaz geri saçılımı |
| **ERA5-Land Aylık (`sd`/`sde`/`rsn`)** (DROUGHT-6R yeniden kullanım) | `~9 km`, aylık | Copernicus (`0 B` yerel yeniden kullanım) | Yalnızca makro-klimatolojik kar bağlamı |
| **MGM Yüksek İrtifa Kar İstasyonları** | Noktasal | `BLOCKED_PERMISSION_REQUIRED` | Kurumsal izin alınmadıkça edinim dışı kalır |

## 3. Önerilen AV-3 Kaynak ve Donanım Bütçesi

- **Smoke Gate:** `<= 20 MiB`
- **Toplam Yeni Dış Veri Transferi:** `<= 250 MiB` (hedefli kış pilot pencereleri; ham küresel sahne indirme yok)
- **Peak OS RSS:** `<= 2 GiB` · **CPU-only:** `<= 2 thread` · **Yeni Yerel Disk:** `<= 2 GiB`
- **Korunan Sınırlar:** `apps/web/` = `0`, `MODEL_NOT_TRAINED`, `official_avalanche_warning=false`, arka plan indirici `false`.
