# AFET360 — MET-6 Hortum ve Dolu Bilimsel Hazırlık Raporu

**Tarih:** 2026-12-16 | **Durum:** `ENVIRONMENT_RESEARCH_ONLY` / `MODEL_NOT_TRAINED` / `NOT_MODEL_READY` / `negative_label_count = 0`

## 1. Hortum Araştırması Hazırlığı (`TORNADO`)
- **Mevcut Boyutlar:** MET-2 `TornadoEventContract` ve coğrafi hassasiyet sözleşmesi; MET-6 kararsızlık (CAPE/CIN), 0–6 km / 0–1 km AGL rüzgâr kesmesi, Bunkers SRH çözünürlük kapısı ve bileşik parametre fizibilitesi.
- **Eksik / Engelli Boyutlar:** Doğrulanmış ulusal kara hortumu & su hortumu kataloğu (MGM/AFAD/ESWD erişim/lisans engelli), radar doğrulamalı fırtına hareketi, bağımsız negatif olay envanteri (`negative_label_count = 0`).
- **Bilimsel Sınır:** Su hortumu ve kara hortumu oluşum ortamları farklıdır; F/EF/IF şiddet derecelendirmesi atmosferik ortam parametrelerinden türetilmez (`calibrated_tornado_probability = NULL`).

## 2. Dolu Araştırması Hazırlığı (`HAIL`)
- **Mevcut Boyutlar:** CAPE/CIN, 0–6 km AGL derin kesme, $0\,^\circ\text{C}$ kuru termometre donma seviyesi geçiş analizi.
- **Eksik / Engelli Boyutlar:** Doğrulanmış yer dolu gözlemi & çap kataloğu, yaş termometre sıfır yüksekliği (wet-bulb zero), fırtına mikrofiziği gözlemleri ve bağımsız doğrulama.
- **Bilimsel Sınır:** Dolu çapı tahmini kapalıdır (`predicted_hail_size_cm = NULL`); yüksek CAPE veya düşük donma seviyesi tek başına belirli santimetrede dolu oluşacağını kanıtlamaz.
