# AFET360 — MODEL-02 Kaynak, Süre ve Maliyet Tahminleri

**Tarih:** 30 Aralık 2026  
**Not:** Bu fazda hiçbir uzak Kaggle oturumu çalıştırılmamıştır; aşağıdaki değerler bounded-memory tasarıma dayalı planlama tahminleridir. `9,39 GiB` ortak arazi rasterı topluca Kaggle'a yüklenmez.

| Ürün | Önerilen Donanım | Tahmini Süre | Peak RAM Hedefi | Maliyet | Kaggle Zaman Sınırı Koruması |
| --- | --- | --- | --- | --- | --- |
| `DR-P1` (Kuraklık) | Kaggle CPU (`4 vCPU`, `16 GiB`) | `25–45 dk` | `<= 6 GiB` | `$0` | `KaggleTimeGuard` (`11 s` limit, `15 dk` marj) |
| `WF-P1` (Orman Yangını) | Kaggle CPU veya T4 GPU *(yalnız kanıtlı fayda varsa)* | `30–60 dk` | `<= 8 GiB` | `$0` | `KaggleTimeGuard` + checkpoint/resume |
| `EQ-P1_P2` (Deprem) | Kaggle CPU (`2–4 vCPU`, `8 GiB`) | `15–25 dk` | `<= 4 GiB` | `$0` | `KaggleTimeGuard` |
| `LS-P1` (Heyelan Rize) | Kaggle CPU (`4 vCPU`, `16 GiB`) | `15–30 dk` | `<= 4 GiB` | `$0` | `KaggleTimeGuard` |
| `TS-P1_P2` (Tsunami) | Kaggle CPU (`4 vCPU`, `16 GiB`) | `20–40 dk` | `<= 6 GiB` | `$0` | `KaggleTimeGuard` |
| `AV-P1` (Çığ PRA) | Kaggle CPU (`4 vCPU`, `16 GiB`) | `15–25 dk` | `<= 4 GiB` | `$0` | `KaggleTimeGuard` |
| `MET-P1` (Meteoroloji) | Engelli (`ERA5 2/105`) | — | — | `$0` | Readiness gate ile durdurulur |
| `FL-P1` (Sel) | Engelli (Etiket/Hidrometri/DTM eksik) | — | — | `$0` | Readiness gate ile durdurulur |
