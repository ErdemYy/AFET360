# AFET360 — DROUGHT-8R Önce / Sonra Karşılaştırma Raporu

| Alan | DROUGHT-8 (V1) | DROUGHT-8R (V2) |
|---|---|---|
| Kanıtlı Bağımsız Olay | `5` (genişletilmiş aralıklar dahil) | `3` (yalnız SHA-256 kanıtlı tam yıllar) |
| Spearman Sıralaması | Basit `argsort` (tie-unaware) | Tie-aware average ranks (`scipy` parity) |
| Bootstrap Blokları | İndeks bazlı | Gerçek ardışık takvim yılı blokları |
| Tüm Tutarlar Eksik Toplam | `0.0` riski | `None` (`NULL`) |
| Strict As-Of | Yalnız `publication_year` | 9-alanlı temporal envelope (`RETROSPECTIVE_ARCHIVE`) |
