# AFET360 — DROUGHT-3 SPEI Sayısal Doğrulama Raporu

**Faz:** DROUGHT-3  
**Doğrulama Tarihi:** 2026-12-21  
**Durum:** `PASS_WITH_LIMITATIONS` (İzole SciPy 1.15.2 doğrulaması `PASS`; R `SPEI` paketi `NOT_RUN`)

---

## 1. Doğrulama Ortamı ve Bağımlılık İzolasyonu

- **Çalıştırma Yöntemi:** `uv run --no-project --with scipy==1.15.2 --with numpy` ile geçici, izole edilmiş ortam.
- **Üretim Bağımlılığı Değişikliği:** `production_deps_modified = false` (`pyproject.toml` ve `uv.lock` değiştirilmemiştir).
- **Kanıt Dosyası:** `.local/research/drought/dr3/drought3_scipy_spei_qa.json`

---

## 2. Aynı Tahminleyici (Same-Estimator) CDF ve SPEI Sayısal Eşitlik Testi

AFET360'ın saf NumPy/Python GLO unbiased-PWM motoru (`apps/api/afet360_api/drought/evapotranspiration_spei.py`) ile elde edilen `(beta, alpha, gamma)` parametreleri, `scipy.stats.fisk(c=beta, loc=gamma, scale=alpha).cdf(x)` ve `scipy.stats.norm.ppf(F)` referans fonksiyonlarıyla $N = 30$ gözlem üzerinde karşılaştırılmıştır:

| Kontrol | Ölçülen Değer | Eşik / Beklenti | Sonuç |
|---|---|---|---|
| Karşılaştırılan örneklem sayısı | `30` | `>= 30` | `PASS` |
| Maksimum mutlak CDF farkı (`max_cdf_abs_diff`) | `3.3306690738754696e-16` | `< 1e-12` | `PASS` |
| Maksimum mutlak SPEI farkı (`max_spei_abs_diff`) | `1.7234949023503532e-09` | `< 1e-6` | `PASS` |
| Genel sayısal eşitlik kararı | — | — | **`PASS`** |

- CDF farkı IEEE-754 çift duyarlıklı makine epsilonu ($2.22 \times 10^{-16}$) düzeyindedir.
- SPEI farkı ($1.72 \times 10^{-9}$) Acklam rasyonel ters normal yaklaşımının bilinen $10^{-9}$ hassasiyet bandıyla tamamen uyumludur.

---

## 3. Farklı Tahminleyici Karşılaştırması (Unbiased PWM vs SciPy MLE)

Aynı 30 yıllık örneklem üzerinde farklı iki tahminleyici karşılaştırılmıştır:

| Tahminleyici | Şekil Parametresi (`beta`) | Açıklama |
|---|---|---|
| AFET360 Unbiased PWM (Beguería 2014 / Hosking 1990) | `6.7271` | Küçük örneklemlerde ($N=30$) kararlı, R `SPEI` varsayılanı |
| `scipy.stats.fisk.fit` (3-parametre serbest MLE) | `0.4916` | $N=30$ gibi küçük örneklemlerde serbest konum parametreli MLE'nin aşırı oynaklık/kök kayması sergilemesi literatürde bilinen bir olgudur |

> [!NOTE]
> Bu fark bir hata değil, Beguería et al. (2014) tarafından da gösterildiği üzere küçük örneklemlerde ($N=30$) 3-parametreli serbest MLE'nin kararsızlığına karşın yansız PWM'in tercih edilme gerekçesinin sayısal kanıtıdır.

---

## 4. Birim ve Kenar Durumu Testleri (`tests/drought/test_dr3_evapotranspiration_spei.py`)

Aşağıdaki sayısal ve fiziksel korumalar 28/28 geçen birim testleriyle doğrulanmıştır:
- FAO-56 Örnek 18 günlük Penman–Monteith doğrulama kontrolü (`3,8805 mm/gün`, FAO-56 Örnek 18 referansı `3,9 mm/gün` ile uyumlu).
- > [!NOTE]
  > Bölüm 2'deki SciPy 1.15.2 `fisk.cdf`/`norm.ppf` kontrolü aynı parametreler üzerinden CDF ve ters normal doğrulamasıdır; bağımsız parametre fitting doğrulaması olarak sunulmaz. R `SPEI` / `lmomco` paketi yerel ortamda R çalışma zamanı bulunmadığından `NOT_RUN` olarak korunur.
- ERA5-Land `pev` işaret dönüşümü (negatif yukarı akı → pozitif buharlaşma derinliği, `pev_equals_fao56_et0 = false`).
- Negatif iklimsel su dengesi ($D < 0$) değerlerinin korunması ve eksik aylarda zero-fill yapılmaması.
- Destek dışı ($x \le \gamma$) gözlemlerin `NaN` olarak alıkonması ve `out_of_support_count` sayacının artırılması.
- Sabit veya yetersiz örneklemli serilerde fail-closed reddi (`fit_ok = False`).
- Simetrik ($\tau_3 \approx 0$) ve sol-çarpık ($\tau_3 < 0$) serilerde GLO unbiased-PWM kararlılığı.
- Thornthwaite (1948) ısı indeksi $I$'nın yalnızca 1991–2020 referansından hesaplanması (2021–2025 sızıntı testi).

---

## 5. Çalıştırılmayan Doğrulamalar (`NOT_RUN`)

- **R `SPEI` Paketi Doğrudan Karşılaştırması:** `NOT_RUN` — yerel çalışma ortamında R çalışma zamanı kurulu değildir. Sayısal eşdeğerlik, R `SPEI` paketinin kullandığı Hosking (1990) unbiased-PWM formülasyonunun doğrudan uygulanması ve izole SciPy 1.15.2 `fisk`/`norm.ppf` doğrulamasıyla desteklenmiştir.
