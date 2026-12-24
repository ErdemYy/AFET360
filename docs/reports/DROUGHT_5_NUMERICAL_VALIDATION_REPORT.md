# AFET360 — DROUGHT-5 Sayısal Doğrulama Raporu

- **İzole SciPy Doğrulaması:** `uv run --no-project --with scipy==1.15.2 --with numpy` (`production_deps_modified = false`).
- **Kontrol Edilen Formüller:** VCI (`100*(x-min)/(max-min)`), TCI (`100*(max-x)/(max-min)`), VHI (`0.5*VCI + 0.5*TCI`), Gringorten ampirik yüzdelik ve Pearson `r`.
- **Float64 Artifact Round-Trip:** `PASS` (`max_abs_diff = 0.0`).
- **Yazılım Birim Testleri:** `tests/drought/test_dr5_vegetation_stress.py` + tüm `tests/drought/` regresyon paketi `PASS` (bilimsel doğrulama ile yazılım testleri ayrı raporlanmıştır).
