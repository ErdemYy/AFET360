# AFET360 — DROUGHT-4 ESA CCI Soil Moisture Pilot Raporu

**Faz:** DROUGHT-4  
**Tarih:** 2026-12-24  
**Edinim Durumu:** **`BLOCKED_TERMS_OR_ACCESS`** (`0 B` transfer)

---

## 1. Ürün Değerlendirmesi (ACTIVE / PASSIVE / COMBINED)

- **ESA CCI / C3S Soil Moisture:** ACTIVE (saçılımölçer), PASSIVE (radyometre) ve COMBINED (birleştirilmiş mikrodalga) olmak üzere 3 akış sunar; yalnızca yüzey (~2–5 cm) nemini temsil eder ve 0–100 cm kök bölgesi ölçümü değildir.
- **Bağımsızlık Sınırı:** COMBINED ürün, çoklu sensörleri GLDAS-Noah arazi modeli klimatolojisine yeniden ölçeklendirerek (CDF-matching) birleştirir; bu nedenle mutlak bağımsız yer gerçeği kabul edilmez.

---

## 2. Kontrollü CDS Pilot Denemesi Sonucu

- `scripts/drought_dr4_soil_moisture_acquisition.py` üzerinden `satellite-soil-moisture` (`combined_passive_and_active`, `month_average`, `2023`, `<= 35 MiB` bütçe sınırı) kontrollü pilot isteği gönderilmiştir.
- Copernicus CDS uç noktası HTTP `400 Bad Request` (`invalid` — veri kümesi sürüm/lisans/parametre kısıtı) döndürmüştür (`0 B` transfer).
- Fail-closed politikası gereği uydurma karşılaştırma metriği üretilmemiş; durum **`BLOCKED_TERMS_OR_ACCESS` / `NOT_ACQUIRED`** olarak kayıt altına alınmıştır.
