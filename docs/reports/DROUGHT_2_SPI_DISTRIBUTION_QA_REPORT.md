# DROUGHT-2 — SPI Dağılım Uygunluğu ve Ampirik Kıyas QA Raporu

- **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`
- **Birincil Yöntem:** `wmo_spi_gamma_mle_mixed_q_v1.0` (2 parametreli Gamma, `loc=0`, Thom 1958 + Newton–Raphson MLE, karma sıfır olasılığı `q`)
- **Ampirik Kıyas Yöntemi:** `gringorten_1963_empirical_spi_v1.0` (`p_i = (mid_rank_i - 0.44) / (N + 0.12)`, eşitlikte deterministik ortalama sıra)

## 1. Dağılım Uygunluk Özeti (8.258 Uygun Hücre × 12 Takvim Ayı × 6 Pencere)

| Pencere | Denenen Takvim-Ayı Fit | Yakınsayan (`CONVERGED`) | Başarısız (`WITHHELD_INVALID_FIT`) | Kuyruk Kırpılan Olasılık (`1e-6`) |
| --- | ---: | ---: | ---: | ---: |
| SPI-1 | 99.096 | 99.096 | 0 | 195 |
| SPI-3 | 99.096 | 99.096 | 0 | 277 |
| SPI-6 | 99.096 | 99.096 | 0 | 6.801 |
| SPI-9 | 99.096 | 99.096 | 0 | 7.834 |
| SPI-12 | 99.096 | 99.096 | 0 | 11.629 |
| SPI-24 | 99.096 | 99.096 | 0 | 17.912 |

## 2. Sıfır Yağış ve Yozlaşma Korumaları
- Sıfır yağış hiçbir zaman yapay `epsilon` ile değiştirilmez; `q = n_zero / n_total` ayrı hesaplanır ve `H(x) = q + (1 - q) * G(x; α, β)` karma dağılımı uygulanır.
- Sabit seri (`CONSTANT_POSITIVE_SERIES`), tümü sıfır (`ALL_ZERO_SERIES`), yetersiz pozitif örnek (`< 10`) veya yakınsama hatasında çıktı `WITHHELD_INVALID_FIT` olarak kapatılır; ampirik Gringorten sonucu sessizce Gamma yerine ikame edilmez.

## 3. Parametre Tahmin Etkisi ve 30 Yıllık Kuyruk Belirsizliği
- `evaluate_gamma_fit_qa()` ampirik Gringorten CDF ile fit edilen Gamma CDF arasındaki `ks_max_deviation`, `cdf_rmse` ve `lower_tail_max_deviation` ($H \le 0.15$) tanılarını üretir.
- Parametreler aynı 30 yıllık (1991–2020) örneklemden tahmin edildiği için standart analitik KS p-değeri geçerli kabul edilmez (`parameter_estimation_affects_ks_pvalue = true`).
- 2021–2025 değerleri 1991–2020 ampirik CDF'i içine fit edilmez.
- `|SPI| = 4.7534` değeri `TAIL_CLIP_EPS = 1e-6` kırpma sınırıdır; keyfî `[-3, 3]` sıkıştırması uygulanmamıştır. Harici referans paketle (SciPy) kıyaslama `.venv`'de SciPy bulunmadığı için `NOT_RUN`'dur; vektörleştirilmiş ↔ skaler iç tutarlılık farkı `≤ 1.2e-7` olarak doğrulanmıştır.
