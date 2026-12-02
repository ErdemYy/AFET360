# AFET360 — İlk 5 GiB Kontrollü Üretim Doğrulama Planı (Extended Cloud Validation)

- **Plan Dosyası:** `scripts/pilot_plans/pkg-04-validation-5gib.json`
- **Durum:** **`NOT_STARTED`** (Antigravity tarafından başlatılmaz; kullanıcı onayıyla Colab üzerinden çalıştırılır)
- **Hedef Paket:** `pkg-04` (VIIRS 2021 Yangın Sezonu Mayıs–Ekim)

## 1. Sert Oturum Sınırları (İlk Ulaşılan Sınırda Dur)

| Parametre | Değer |
| --- | --- |
| Maksimum gerçek transfer | **`5 GiB`** (`5.368.709.120 B`, retry/partial dahil) |
| Maksimum granül çifti | **`30` çift** (mevcut 5 pilot çifti yeniden indirilmez!) |
| Maksimum çalışma süresi | **`30 dakika`** (`1.800 sn`) |
| Worker / İşlemci | Tek worker, CPU-only, maks `2` CPU thread |
| RAM / Geçici disk | Maks `2 GiB` RAM, maks `2 GiB` geçici ham disk |
| Otomatik sonraki paket | **KAPALI** (`SINGLE_PACKAGE`) |

## 2. Pilot (5 Çift) ile Karşılaştırılacak Ölçümler

Bu oturum tamamlandığında şu metrikler 5 çiftlik pilot (`20,58 MiB/s`, `65,33 sn`, `1.011,36 MiB` RAM, `0` retry) ile karşılaştırılacaktır:
- Sürekli indirme hızı (`sustained throughput`, MiB/s), ortalama ve p95 indirme süresi
- Çift başına bilimsel işleme süresi (sn)
- Retry sayısı ve başarısız çift sayısı
- Pik RAM (MiB), pik geçici ham disk (MiB) ve kalıcı işlenmiş çıktı boyutu (KiB/MiB)
- Checkpoint & journal kararlılığı, gerçek transfer (GiB) ve toplam oturum süresi (dk)

**Bilimsel Sınır:** 5 çiftlik pilot veya 30 çiftlik genişletilmiş doğrulama hızı, tüm 8.193 çiftlik arşiv için garanti performans olarak iddia edilmez; kısmi paket çıktılarından negatif eğitim etiketi üretilmez.
