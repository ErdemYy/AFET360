# DROUGHT-2 — Ulusal Meteorolojik Kuraklık (SPI) Raporu

Statü: `REVIEW_REQUIRED_WITH_LIMITATIONS` · `MODEL_NOT_TRAINED` · `NOT_MODEL_READY` · `official_drought_declaration=false` · `forecast_active=false` · `apps/web/` değişikliği `0`.

## 1. Girdi ve kapsam
- Kaynak: mevcut ERA5-Land aylık Grup A (`tp`) arşivi, 5 dosya, SHA-256 yeniden doğrulandı; **yeni dış transfer 0 B** (SPI çalıştırması).
- Aylar: 1989–2025 = 444 (warm-up 24, referans 360, değerlendirme 60). Türkiye ile kesişen 8.613 hücre; 444 ayın tamamı geçerli **8.258** hücre uygun, **355** hücre hariç (kıyı/iç su maskesi).
- Pencereler: SPI-1/3/6/9/12/24, takvim ayına özgü Gamma + karma `q` (bkz. `DROUGHT_SPI_SCIENTIFIC_PROTOCOL.md`).

## 2. Fit ve değer sayıları (her pencere için)
| Pencere | Denenen fit | Başarılı | Başarısız | Geçerli referans SPI | Geçerli değerlendirme SPI | Kırpılan olasılık |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| SPI-1 | 99.096 | 99.096 | 0 | 2.972.880 | 495.480 | 195 |
| SPI-3 | 99.096 | 99.096 | 0 | 2.972.880 | 495.480 | 277 |
| SPI-6 | 99.096 | 99.096 | 0 | 2.972.880 | 495.480 | 6.801 |
| SPI-9 | 99.096 | 99.096 | 0 | 2.972.880 | 495.480 | 7.834 |
| SPI-12 | 99.096 | 99.096 | 0 | 2.972.880 | 495.480 | 11.629 |
| SPI-24 | 99.096 | 99.096 | 0 | 2.972.880 | 495.480 | 17.912 |

Uzun pencerelerde kırpma sayısı belirgin artıyor; bu, 30 yıllık referansın dışında kalan 2021–2025 toplamlarının Gamma kuyruğunun ötesine düştüğünü gösterir (aşağıdaki sınırlamaya bakın).

## 3. Doğrulama kanıtı (yazılım)
- Vektörleştirilmiş motor, skaler referans motorla karşılaştırıldı: 2.520 SPI değerinde maksimum mutlak fark `1,2e-7`; özel fonksiyonlar (`digamma`, regularize eksik gama, ters normal) skalerle `≤ 1,5e-9`. Bu yalnız **yazılımın kendi içinde tutarlılığıdır**; harici referans paketle (SciPy kurulu değil) karşılaştırma yapılmadı → `NOT_RUN`.
- Sentetik testler `is_synthetic=true` ile işaretlidir (`tests/drought/test_dr2_meteorological_drought.py`).

## 4. Performans (ölçülen)
Toplam `162,4 s`; SPI fit+değerlendirme `64,7 s`; **OS Peak RSS `435,9 MiB`** (≤ 2 GiB); Python traced peak `308,7 MiB` (ayrı ölçüm); DROUGHT-2 yerel disk `73,1 MiB` (≤ 3 GiB); CPU, ≤ 2 thread. Çıktı: `.local/research/drought/dr2/era5_land_turkiye_spi_1_3_6_9_12_24_1989_2025.npz` (`76.622.763 B`, SHA-256 `7c07c9a5…bae84`), Git dışında.

## 5. İlk çalıştırmada bulunan ve düzeltilen hatalar (şeffaflık)
1. Warm-up (1989–90) ayları için SPI üretiliyor ve epizot tespitine giriyordu (sahte `1989-12..1990-08` epizodu). Düzeltildi: warm-up yalnız bağlam, SPI `NULL`.
2. OS Peak RSS ilk koşuda `0,0` ölçüldü (64-bit handle). Düzeltildi.
3. Epizotlar kuyruk kırpılan ay sayısını taşımıyordu. Eklendi (`tail_clipped_months`, `min_spi_is_tail_clip_bound`).

## 6. Sınırlamalar
- Tek ürünlü yeniden analiz; bağımsız doğrulama yok (CHIRPS/GPCC `NOT_ACQUIRED`, bkz. çok kaynaklı pilot raporu).
- `|SPI| = 4,7534` kırpma sınırıdır; bu değere ulaşan sonuçlar "en az bu kadar aşırı" anlamına gelir, büyüklük ölçüsü değildir.
- 30 yıllık örneklemde SPI ≤ −2 kuyruğu belirsizdir; Gamma varsayımı kuyrukta test edilmemiştir (KS p-değeri parametre tahmini nedeniyle geçersiz).
- 2021–2025 çıktıları `OUT_OF_REFERENCE_APPLICATION`'dır, tahmin/model doğrulaması değildir.
