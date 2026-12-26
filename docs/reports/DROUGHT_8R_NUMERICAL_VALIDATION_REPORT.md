# AFET360 — DROUGHT-8R Sayısal Doğrulama (Tie-Aware Spearman & SciPy Parity) Raporu

- **Düzeltme:** `_rank_array()` yerine tie-aware `compute_average_ranks_tie_aware()` eklendi.
- **Kronolojik Bootstrap:** Eksik yıllar asla bitişik sayılmaz; yalnız ardışık takvim yılları 2-yıllık blok oluşturur.
- **İzole `scipy==1.15.2` Doğrulaması:** Tie içeren serilerde `scipy.stats.spearmanr` ile `0.0` fark doğrulandı.
