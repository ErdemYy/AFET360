# AFET360 — LS-0 Kabul Matrisi

**Tarih:** 15 Aralık 2026 · **Genel Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

| No | Kabul Kriteri | Kanıt / Konum | Durum |
| :---: | --- | --- | :---: |
| 1 | Read-only Git, worktree, Alembic & runtime denetimi tamamlandı | `LS_0_FOUNDATION_REPORT.md` + final raporu | PASS |
| 2 | `main` (`01c7b99`) tabanlı izole branch `antigravity/landslide-ls0-foundation` ve `AFET360-Landslide` worktree'si | `git worktree list` | PASS |
| 3 | Mevcut PR #6–#13, `main` ve Wildfire Colab/Drive dokunulmadı | `git status`, bağımsız worktree | PASS |
| 4 | Hakemli Türkiye & uluslararası literatür (25 doğrulanmış referans, uydurma DOI yok) | `docs/landslide/LANDSLIDE_LITERATURE_REVIEW.md` | PASS |
| 5 | 12 bilimsel kavram ayrımı ve değişmez sınırlar kodlandı | `contracts.py`, `LANDSLIDE_SCIENTIFIC_FOUNDATION.md` | PASS |
| 6 | 4 boyutlu Varnes/Cruden-Varnes/Hungr (2014) taksonomisi + ham terim + alt modül kancaları | `taxonomy.py`, `LANDSLIDE_TAXONOMY.md` | PASS |
| 7 | Ulusal + uluslararası kaynak sicili (24 metadata alanı, fail-closed lisans, EGMS `NO_TURKEY_COVERAGE`) | `source_registry.py`, `LANDSLIDE_DATA_SOURCE_REGISTRY.md` | PASS |
| 8 | Sınırlı metadata probları (`186,65 KiB` << `50 MiB`, kalıcı ham yazım `0 B`) | `LANDSLIDE_DATA_SOURCE_REGISTRY.md` §3 | PASS |
| 9 | Ulusal 81 il coğrafya, CRS, mekânsal birim & 6 puanlı pilot + holdout önerisi | `geography.py`, `LANDSLIDE_SCIENTIFIC_FOUNDATION.md` | PASS |
| 10 | Tarihsiz poligon `occurrence_date=None`, eksik geometri, kaynak vs kanonik olay ayrımı | `contracts.py`, `test_ls0_foundation.py` | PASS |
| 11 | Model fizibilitesi & ön-kayıtlı doğrulama protokolü (`MODEL_NOT_TRAINED`, AHP/Newmark sınırı) | `LANDSLIDE_MODEL_FEASIBILITY.md`, `LANDSLIDE_SCIENTIFIC_VALIDATION_PROTOCOL.md` | PASS |
| 12 | 6 çapraz afet ilişkisi (`causal_claim_allowed=False`) | `capabilities.py` | PASS |
| 13 | 6 salt okunur `/api/v1/landslide/*` endpoint'i, minimum router kaydı | `routes.py`, `main.py` | PASS |
| 14 | Veritabanı tasarımı (11 tablo) & Alembic çakışma analizi (LS-0'da `0010` korundu) | `LANDSLIDE_DATABASE_DESIGN.md` | PASS |
| 15 | 12 zorunlu doküman + ortak dokümanlarda hedefli LS-0 güncellemeleri | `docs/landslide/`, `docs/reports/`, `docs/*.md` | PASS |
| 16 | Sıfır frontend değişikliği (`apps/web/` 0 dosya) + Codex handoff | `git diff --stat apps/web/`, `LANDSLIDE_FRONTEND_HANDOFF.md` | PASS |
| 17 | Birim & API testleri, Ruff, Mypy, format, güvenlik | `tests/landslide/test_ls0_foundation.py` & kalite kapıları | PASS |
| 18 | Yerel canlı Docker PostGIS entegrasyonu | Yerel Docker Desktop kapalı (otomatik başlatılmaz); CI'da çalıştırılır | NOT_RUN_LOCAL |
| 19 | Bilimsel model doğrulaması | LS-0'da model eğitimi yasak (`MODEL_NOT_TRAINED`) | NOT_APPLICABLE_LS0 |
| 20 | Kullanıcı onayı (pilotlar, ölçek, çözünürlük, LS-0 kabulü) | Kullanıcı incelemesi beklenir | REVIEW_REQUIRED |
