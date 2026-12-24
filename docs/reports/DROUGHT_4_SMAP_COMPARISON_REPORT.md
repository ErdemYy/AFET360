# AFET360 — DROUGHT-4 NASA SMAP L3 / L4 Değerlendirme ve Erişim Raporu

**Faz:** DROUGHT-4  
**Tarih:** 2026-12-24  
**Edinim Durumu:** **`AUTH_REQUIRED` / `NOT_ACQUIRED`** (`0 B` transfer)

---

## 1. Ürün Ayrımı ve Bilimsel Değerlendirme (NSIDC Dokümantasyonu)

| Ürün | Destek Derinliği | Çözünürlük | Fiziksel Doğa |
|---|---|---|---|
| **SMAP L3 (`SPL3SMP`)** | Yüzey (~0–5 cm) | 36 km EASE-Grid (günlük) | L-bant pasif mikrodalga parlaklık sıcaklığından ($T_B$) doğrudan yüzey geri kazanımı (retrieval). Yoğun bitki örtüsü, kar, donmuş toprak, açık su ve RFI kalite bayraklarıyla filtrelenmelidir. |
| **SMAP L4 (`SPL4SMGP`)** | Yüzey (0–5 cm) + Kök bölgesi (0–100 cm) | 9 km EASE-Grid (3-saatlik) | **Doğrudan uydu ölçümü değildir:** SMAP L1C $T_B$ gözlemlerinin NASA GEOS Catchment Arazi Yüzey Modeli'ne EnKF veri asimilasyonu ile birleştirilmesiyle üretilir (sensör kesintisinde open-loop model çalışır). |

---

## 2. Erişim ve Kimlik Doğrulama Durumu

- Yerel ortam denetimi (`$HOME\.netrc = False`, `$env:EARTHDATA_TOKEN = False`): NASA Earthdata Login kimlik bilgileri yapılandırılmamıştır.
- Proje güvenlik politikası gereği kimlik bilgisi uydurulmamış ve yetkisiz indirme denenmemiştir (`0 B` transfer).
- NASA SMAP L3/L4 pilotu **`AUTH_REQUIRED` / `NOT_ACQUIRED`** olarak kayıt altındadır; kullanıcı Earthdata token sağladığında gelecek bir QA/pilot adımında `<= 35 MiB` bütçeyle kontrollü Türkiye subset karşılaştırması yapılabilir.
