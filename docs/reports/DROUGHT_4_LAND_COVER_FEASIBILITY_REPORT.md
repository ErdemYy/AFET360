# AFET360 — DROUGHT-4 Arazi Örtüsü ve Sulama Fizibilite Raporu

**Faz:** DROUGHT-4  
**Tarih:** 2026-12-24  
**Durum:** `FEASIBILITY_ONLY` (Tarım maskesi: `FEASIBILITY_ONLY_NOT_ACQUIRED` · Sulama maskesi: `NOT_AVAILABLE`)

---

## 1. Kaynak Fizibilite Özeti

| Kaynak | Kapsam / Referans Yılı | Durum | Açıklama |
|---|---|---|---|
| **CORINE Land Cover 2018 (CLMS)** | 100 m Avrupa/Türkiye, 2018 referansı | `FEASIBILITY_ONLY_NOT_ACQUIRED` | DROUGHT-1'de fizibilite kaydedildi; büyük ölçekli indirme bu fazın 150 MiB bütçesinde yapılmadı. Referans yılı 2018 güncellik sınırı taşır. |
| **ESA WorldCover (10 m)** | 2020 / 2021 küresel | `FEASIBILITY_ONLY_NOT_ACQUIRED` | Yüksek çözünürlüklü 10 m karolar büyük transfer gerektirir; gelecekte seçilmiş tarım havzası pilotu için adaydır. |
| **Sulanan / Sulanmayan Tarım Maskesi** | Ulusal parsel/sulama envanteri | **`NOT_AVAILABLE`** | Resmî doğrulanmış sulama maskesi açık erişimli değildir; sulanan ve kuru tarım ayrımı yapılmamıştır. |

---

## 2. Korumalar

- Türkiye'deki 8.258 geçerli kara hücresinin tamamı tarım arazisi olarak sınıflandırılmaz.
- Gerçek tarım maskesi mevcut olmadığından `total_cropland_area_km2` ve `valid_cropland_data_area_km2` için sentetik veya uydurma sayı üretilmemiştir (`NULL` / `NOT_AVAILABLE`).
- Toprak nemi göstergeleri arazi örtüsünden bağımsız genel arazi kuraklık araştırma sinyali sunar; ürün bazlı tarımsal zarar doğrulaması değildir.
