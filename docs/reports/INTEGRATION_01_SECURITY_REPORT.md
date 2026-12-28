# AFET360 — INTEGRATION-01 Güvenlik ve Kalite Kapısı Raporu

**Tarih:** 28 Aralık 2026  
**Durum:** `PASS` (tüm güvenlik kapıları sıfır gevşetme ile geçti)

## 1. Yerel Güvenlik Tarama Sonuçları (`scripts.quality Security`)

| Kontrol | Araç / Kapsam | Çıkış Kodu | Süre | Sonuç |
| --- | --- | --- | --- | --- |
| Gizli bilgi taraması | `gitleaks 8.30.0` (git + çalışma dizini) | `0` | 59,282 s | **PASS** (0 bulgu) |
| Python bağımlılık denetimi | `uv-audit` (`uv.lock`) | `0` | 0,968 s | **PASS** (0 bulgu) |
| Node/Web bağımlılık denetimi | `pnpm-audit` (`pnpm-lock.yaml`) | `0` | 9,641 s | **PASS** (0 bulgu) |
| GitHub Actions iş akışı denetimi | `actionlint 1.7.11` | `0` | 1,984 s | **PASS** (0 bulgu) |
| Statik kod analizi (tam depo) | `ruff check apps/api tests scripts infrastructure/alembic` | `0` | — | **PASS** (`All checks passed!`) |
| Tip güvenliği | `mypy apps/api/afet360_api/integration apps/api/afet360_api/main.py` | `0` | — | **PASS** (7 dosya, 0 hata) |

## 2. Veritabanı RBAC ve En Az Yetki Doğrulaması
- **`afet360_app`:** 488 uygulama tablosundan tüm afet ve `integration` tablolarında yalnız `SELECT` (10 Kuraklık-5 uydu/bitki tablosu onarıldı), 8 iç `operational.*` tablosunda `SELECT=False`, tüm afet şemalarında `INSERT/UPDATE/DELETE=False`.
- **`afet360_importer`:** `NOLOGIN`, `NOSUPERUSER`, `NOCREATEDB`, `NOCREATEROLE`, `NOREPLICATION`; yalnız izinli afet ve `integration` tablolarında `SELECT/INSERT/UPDATE`, `DELETE=False`, `operational.jobs SELECT=False`.
- **Güvenlik kuralı gevşetmesi:** `0` (hiçbir kural devre dışı bırakılmamıştır).
- **Git'e alınan ham veri / sır / model ağırlığı:** `0 B`.
