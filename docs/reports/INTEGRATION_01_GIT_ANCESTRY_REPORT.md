# AFET360 — INTEGRATION-01 Git Ancestry ve Birleştirme Raporu

**Tarih:** 28 Aralık 2026  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. Gerçek Git Ancestry ve Merge-Base Matrisi

`git merge-base --is-ancestor` ile doğrulanmış üst-soy ilişkisi:

| Referans | HEAD SHA | `TS_PR64` Atası mı? | `TS_PR64` İlerisi | `main` İlerisi | `merge-base(TS_PR64)` |
| --- | --- | --- | --- | --- | --- |
| `main` | `01c7b99b24` | Evet (`True`) | 0 | 0 | `01c7b99b24` |
| `MET_PR29` | `209b066399` | Evet (`True`) | 0 | 25 | `209b066399` |
| `DR_PR42` | `6c1da32158` | Evet (`True`) | 0 | 56 | `6c1da32158` |
| `AV_PR53` | `4167f9ebf0` | Evet (`True`) | 0 | 79 | `4167f9ebf0` |
| `TS_PR64` | `87472a0062` | Evet (`True`) | 0 | 93 | `87472a0062` |
| `EQ_PR7` | `0b73b71101` | Hayır (`False`) | 75 | 75 | `01c7b99b24` |
| `FL_PR12` | `50812c04f2` | Hayır (`False`) | 18 | 18 | `01c7b99b24` |
| `LS_PR18` | `44bc0b6d00` | Hayır (`False`) | 17 | 17 | `01c7b99b24` |

## 2. Entegrasyon Tabanı Seçim Gerekçesi
- `antigravity/tsunami-ts9-final-backend-review` (`87472a0062dd2a1c72e15136a45a03d18d8e2fb1`, PR #64), halihazırda `main` + `Meteorology (PR #29)` + `Drought (PR #42)` + `Avalanche (PR #53)` + `Tsunami (PR #64)` zincirini doğrusal ve çakışmasız şekilde içermektedir (`0` `apps/web/` değişikliği).
- Stacked PR zincirindeki ortak commit'ler tekrar birleştirilmemiştir.
- Yalnızca `main`'den bağımsız dallanan 3 backend modülü entegre edilmiştir:
  1. `FL_PR12` (`50812c04f2`): `git merge --no-ff` ile eklendi (`0` frontend dosyası).
  2. `LS_PR18` (`44bc0b6d00`): `git merge --no-ff` ile eklendi (`0` frontend dosyası).
  3. `EQ_PR7` (`0b73b71101`, FROZEN): 65 adet `apps/web/` frontend dosyası içerdiğinden, INTEGRATION-02 frontend birleştirmesinde sahte silme (deletion) çatışması üretmemek için `apps/web/` dışındaki 251 backend/migration/test/dokümantasyon dosyası temiz olarak aktarıldı ve `main.py` ile `env.py` birleştirildi.

## 3. Çözülen Git ve Kod Çakışmaları (11 Ortak Dosya)
1. `apps/api/afet360_api/main.py`: 7 afet router'ı + `integration_router` tek FastAPI uygulamasında birleştirildi.
2. `infrastructure/alembic/env.py`: `earthquake_models.metadata` (tüm `science` tablolarını kapsayan üst metadata) bağlandı.
3. `scripts/quality_recovery.py`: `REQUIRED_HEAD = "int_0002_permissions_and_audit"`, 9 şema fingerprint kapsamı, `science_tables = 58`, `enabled_triggers = 143` güncellendi.
4. `scripts/quality_security.py`: `TS_PR64` üst kümesi korundu (tüm afet false-positive doğrulama hash'leri dahil).
5. `.graphifyignore`: `TS_PR64` (Meteorology/Drought/Avalanche/Tsunami) + Flood + Landslide allowlist girdileri birleştirildi.
6. `docs/DATA_SOURCES.md`: Flood FL-2C ve Landslide LS-0 bölümleri korundu.
7. `tests/api/test_science_db.py` ve `tests/api/test_operations_db.py`: `science` tablo sayısı `58`, trigger sayısı `129` olarak birleşik şema ile hizalandı.
8. `docs/PROJECT_STATUS.md` ve `docs/AGENT_HANDOFF.md`: Entegrasyon sonunda güncellendi.

## 4. Korunan Branch ve Worktree'ler
- `main`, `origin/main` ve 59 mevcut worktree'nin hiçbirinde commit, rebase, reset, clean veya force-push yapılmamıştır.
