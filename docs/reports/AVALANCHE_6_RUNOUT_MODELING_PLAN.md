# AFET360 — AVALANCHE-6 Çığ Hareketi ve Yayılım (Runout) Modelleme Planı

**Tarih:** 27 Aralık 2026 · **Durum:** **`PLANNED_NOT_STARTED`** (Kullanıcı açık onayı olmadan başlatılmaz)

## 1. Önerilen Fiziksel ve Ampirik Runout Yöntemleri

AV-6 aşamasında AV-4R kesin raster-poligonize PRA başlangıç alanları (`643` aday poligon) üzerinde iki katmanlı, açık kaynaklı ve bilimsel olarak doğrulanabilir akış/yayılım yaklaşımı önerilmektedir:

1. **Topografik / Ampirik Referans (Alpha–Beta / Runout Ratio — Lied & Bakkehøi 1980; McClung et al. 1989):**
   - Hızlı tarama ve büyük ölçekli duyarlılık sınırı olarak yalnızca araştırma zarfı (`RESEARCH_RUNOUT_ENVELOPE_ONLY`); kalibre edilmemiş Türkiye parametreleri açıkça etiketlenir.
2. **Fiziksel Dinamik Akış Modeli — Açık Kaynak AvaFrame (`com1DFA` / Voellmy–Salm sürtünme modeli: $\mu$ kuru sürtünme ve $\xi$ türbülanslı sürtünme):**
   - AV-4R kesin raster-poligonize başlangıç alanları + AV-1R 30 m Copernicus DEM üzerinde belgelenmiş Türk çığ vakaları (Bayburt/Üzengili, Van/Bahçesaray, Rize/Kaçkarlar) için geriye dönük (back-calculation) parametre duyarlılık analizi (`μ ∈ [0,155..0,30]`, `ξ ∈ [1000..2000 m/s²]`, salınım derinliği $d_0$ duyarlılığı).
   - **Bilimsel sınır:** Geriye dönük duyarlılık çalışması resmî çığ tehlike haritası veya yerleşim tahliye sınırı değildir; kalibrasyon için gerçek saha enkaz (debris) haritalaması zorunludur.

## 2. Gerekli Veri ve Kaynak Bütçesi (AV-6 Önerisi)

| Bileşen | Kaynak | Tahmini Yeni Transfer | Yerel Disk / Bellek |
| --- | --- | ---: | --- |
| DEM & PRA Poligonları | AV-1R DEM + AV-4R `v2r` PRA yeniden kullanımı | `0 B` | Mevcut arşiv |
| Açık Kaynak Akış Kütüphanesi / Kendi Saf-Python Voellmy–Salm veya AvaFrame | PyPI / kilitli `uv.lock` (ayrı onay) | `<= 30 MiB` | `<= 200 MiB` |
| Sentinel-1 SAR Çığ Enkazı (Debris) Fizibilite Pilotları (opsiyonel) | Copernicus / Planetary Computer (2 vaka) | `<= 150 MiB` (smoke `<= 20 MiB`) | `<= 1 GiB` |
| **Toplam Önerilen AV-6 Bütçesi** | — | **`<= 180 MiB`** | **`<= 1,5 GiB`, Peak RSS `<= 2 GiB`** |

**Not:** AV-6 kesinlikle başlatılmamıştır; kullanıcı incelemesi ve açık onayı beklenmektedir.
