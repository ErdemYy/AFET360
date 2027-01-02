# AFET360 — MODEL-02 Güvenlik Düzeltme Raporu (`pnpm-audit`)

- **Tarih:** 1 Ocak 2027
- **Dal / PR:** `antigravity/model02-multihazard-kaggle-training` (PR #74)
- **Tetikleyen CI Koşusu:** Run `53136610907` (`18/19 PASS`, `1/19 FAIL: pnpm-audit`)

---

## 1. Doğrulanan Güvenlik Bildirimi (Gerçek `pnpm audit --json` Çıktısı)

| Alan | Doğrulanan Değer |
| --- | --- |
| **Advisory ID / GHSA** | `1255210` / **`GHSA-2xrw-5p2q-h55j`** (`https://github.com/advisories/GHSA-2xrw-5p2q-h55j`) |
| **Başlık & CWE** | `js-yaml: Uncontrolled Resource Consumption` (`CWE-400`, `CWE-407`) |
| **Şiddet** | **`high`** (`0` critical, `0` moderate, `0` low) |
| **Etkilenen Paket & Sürüm** | `js-yaml@4.3.2` (etkilenen aralık: `>=4.0.0 <4.3.3`) |
| **Düzeltilmiş Sürüm** | **`js-yaml@4.3.3`** (`>=4.3.3`) |
| **Bağımlılık Zinciri** | `apps/web > eslint > @eslint/eslintrc > js-yaml` *(ve `eslint-config-next > ... > eslint > @eslint/eslintrc > js-yaml`)* — yalnızca **`devDependency`** |

---

## 2. Uygulanan Minimal Düzeltme ve Korunan Sınırlar

- **Değiştirilen Tek Dosya:** Yalnızca **`pnpm-lock.yaml`** (`js-yaml@4.3.2 → 4.3.3`, `+4 / -4` satır).
- **`package.json` Değişikliği:** **`0`** (`@eslint/eslintrc` zaten `^4.1.0` aralığına izin verdiği için manifest değişikliği gerekmedi).
- **Frontend (`apps/web/`) Tasarım & İşlev Değişikliği:** **`0`**.
- **Güvenlik Kuralı / Allowlist Gevşetmesi:** **`0`** (hiçbir bulgu gizlenmedi veya allowlist eklenmedi).
- **Doğrulama:** `pnpm audit` → **`No known vulnerabilities found`** (`exit=0`); ESLint, TypeScript (`typecheck`), Vitest, Next.js `build` ve PR #74 Exact-Head Full CI regresyonları doğrulandı.
