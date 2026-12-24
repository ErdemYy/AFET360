# AFET360 — DROUGHT-4 SSMI Sayısal Doğrulama Raporu

**Faz:** DROUGHT-4  
**Tarih:** 2026-12-24  
**Kanıt Dosyası:** `.local/research/drought/dr4/drought4_scipy_ssmi_qa.json`  
**Üretim Bağımlılığı Değişikliği:** `production_deps_modified = false`  
**Durum:** `PASS`

---

## 1. İzole SciPy 1.15.2 Tie-Aware Gringorten Eşitlik Doğrulaması

`uv run --no-project --with scipy==1.15.2 --with numpy` geçici ortamında, kasıtlı eşitlikler (ties) içeren $N = 30$ örneklem üzerinde `fit_ssmi_empirical_reference` + `eval_ssmi_empirical_matrix` çıktıları doğrudan `scipy.stats.rankdata(method='average')` ve `scipy.stats.norm.ppf` ile karşılaştırılmıştır:

| Kontrol | Ölçüm | Eşik | Sonuç |
|---|---:|---:|---|
| Karşılaştırılan örneklem (eşitlikler dâhil) | `30` | `>= 30` | `PASS` |
| Maksimum yüzdelik mutlak farkı (`max_percentile_abs_diff`) | `2,94e-07` | `< 1e-4` | `PASS` |
| Maksimum SSMI mutlak farkı (`max_ssmi_abs_diff`) | `1,12e-07` | `< 1e-5` | `PASS` |
| Genel karar | — | — | **`PASS`** |

- Farkların tamamı `float32` depolama yuvarlama hassasiyeti ($10^{-7}$) düzeyindedir.
- Birim testleri (`tests/drought/test_dr4_soil_moisture.py`) sıfır değerlendirme sızıntısı, sabit seri reddi, eksik katman reddi, gün ağırlıklı kayan ortalama (artık yıl dâhil), donmuş toprak/kar bağlamı, API 90 rota bütünlüğü ve `dr_0005` migration güvenliğini doğrular.
