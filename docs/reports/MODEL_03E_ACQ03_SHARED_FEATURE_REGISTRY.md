# AFET360 — MODEL-03E-ACQ-03: Çok Afetli Ortak Toprak Özellik Sicili

**Tarih:** 2027-01-02 · **Kaynak:** ISRIC SoilGrids 2.0 (`CC-BY-4.0`, `250 m` IGH) · **Yeni Model Eğitimi:** `false`

---

## 1. Afet Bazlı Yeniden Kullanım Sözleşmesi ve Fiziksel Sınırlar

| Afet Modülü | Kullanılabilir SoilGrids 2.0 Katmanları | Bilimsel Rol (Vekil / Kovaryat) | Kesin Bilimsel Sınır (NE DEĞİLDİR?) |
| --- | --- | --- | --- |
| **Heyelan (`LS`)** | `clay`, `sand`, `silt`, `bdod`, `cfvo`, `soc` (`0-5cm`, `30-60cm`) | Yamaç malzemesi bileşimi, su tutma ve gözeneklilik vekilleri | **Ana kaya derinliği, kayma yüzeyi derinliği, kohezyon veya kesme dayanımı ölçümü DEĞİLDİR.** |
| **Sel ve Taşkın (`FL`)** | `clay`, `sand`, `silt`, `bdod`, `cfvo` (`0-5cm`, `30-60cm`) | Yüzeysel akış / infiltrasyon ve CN (Curve Number) araştırma vekili | **Ölçülmüş doygun hidrolik iletkenlik (`Ksat`) veya hidrojeolojik sızma ölçümü DEĞİLDİR.** |
| **Kuraklık (`DR`)** | `clay`, `sand`, `silt`, `soc`, `bdod` (`0-5cm`, `30-60cm`) | Kök bölgesi kullanılabilir su kapasitesi (`AWC`) araştırma kovaryatı | **Gerçek zamanlı veya ölçülmüş toprak nemi DEĞİLDİR.** |
| **Orman Yangını (`WF`)** | `clay`, `sand`, `soc`, `bdod` (`0-5cm`) | Bitki su stresi ve toprak su tutma araştırma kovaryatı | **Yanıcı madde envanteri veya yakıt nemi ölçümü DEĞİLDİR.** |

---

## 2. Zorunlu Kullanım ve Provenance Kuralları

1. **Çözünürlük Dürüstlüğü:** Tüm türetilmiş tablolarda `source_resolution_m = 250` ve `source_crs = EPSG:152160` saklanır; `30 m` DEM ile birleştirilirken sahte `30 m` toprak katmanı oluşturulmaz.
2. **Belirsizlik Şeffaflığı:** `Q0.05` / `Q0.95` katmanları edinilmediğinden (`uncertainty_layers_acquired = false`), model belirsizliği SoilGrids kaynak belirsizliği ölçülmüş gibi raporlanmaz.
3. **Homojenlik Yasağı:** İl veya havza ortalamaları yerel nokta/yamaç birimi değeri olarak atanamaz; yerel modellemede ilgili geometrinin kendi `250 m` pikselleri kullanılır.
4. **Aktivasyon Yasağı:** Bu ortak sicil salt okunur araştırma altyapısıdır; hiçbir yeni afet modeli eğitilmemiş veya aktive edilmemiştir (`forecast_active = false`, `official_warning = false`).
