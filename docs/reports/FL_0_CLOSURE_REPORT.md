# AFET360 — Phase FL-0 Kapanış Raporu (Güvenlik Uzlaştırması ve Koşullu Kabul)

**Tarih:** 14 Aralık 2026  
**Ajan:** Google Antigravity  
**Dal / PR:** `antigravity/flood-fl0-foundation` · Draft PR #10  
**FL-0 Kapanış Durumu:** **`ACCEPTED/CLOSED — DOCUMENTED_SCIENTIFIC_LIMITATIONS`**  
**Doğrulayan Güvenlik Uzlaştırma Commit'i:** `9d44159452ca6811657e9d71bf7df70fa3b7f1a6` (`fix(flood): reconcile inherited security quality gates`)  
**Doğrulayan GitHub Actions CI:** Run **`49285764568`** — **`19/19 PASS` (`conclusion: success`)**

---

## 1. İki Miras Güvenlik Kapısının Çözümü

1. **`pnpm-audit` Uzlaştırması (`pnpm-workspace.yaml` + `pnpm-lock.yaml`):**
   - PR #6 (`1e1ebc86`) ile uyumlu yalnızca iki kapsam-daraltmalı override eklendi: `'cross-spawn@>=7.0.0 <7.1.1': '^7.1.1'` (`7.1.2`) ve `'minimatch@>=11.0.6 <=11.0.9': '^11.0.10'` (`11.0.12`).
   - `minimumReleaseAge: 1440`, `allowBuilds` ve `apps/web/` kaynak kodları aynen korundu.
   - Doğrulama: `pnpm install --frozen-lockfile` (`exit=0`), `pnpm audit --json` (**0 bulgu**, `exit=0`), ESLint (`exit=0`), `tsc --noEmit` (`exit=0`), Vitest (**12/12 PASS**), Next.js production build (`exit=0`).
2. **`gitleaks` Uzlaştırması (`scripts/quality_security.py`):**
   - Önceki 136 tarihsel `mode: "git"` bulgusu incelendi; tamamının başka dallardaki (`wildfire`, `earthquake`, `cloud-acquisition`) 6 dosyadaki belgelenmiş `generic-api-key` false-positive satırları olduğu doğrulandı (gerçek sır bulunmadı, FL-0 dosyalarında 0 bulgu).
   - PR #6 (`a6d996c`) ile uyumlu, yalnızca içerik/regex/SHA-256 doğrulamalı dar `verified_false_positive_finding` fonksiyonu eklendi; geniş izin listesi, kural kapatma veya geçmiş yazma uygulanmadı.
   - GitHub Actions Run `49285764568` üzerinde **`gitleaks` PASS**, **`pnpm-audit` PASS**, toplam **`19/19 PASS`** alındı.

---

## 2. Korunan Bilimsel Sınırlamalar (FL-0 Koşullu Kabul)

- 51 Crossref-doğrulanmış DOI kaydı yalnızca bibliyografik metadata doğrulamasıdır; tam makale ve model geçerlemesi sonraki fazlarda yapılır.
- Yerel TLS sertifika zinciri hataları (AFAD, ECMWF, GRDC) sağlayıcının küresel erişilemezliği değil, yerel sertifika doğrulama engeli olarak sınıflandırılır; TLS asla kapatılmaz.
- DSİ AGİ, MGM istasyon/radar ve SYGM resmî dijital havza poligonları açık makine-okunur erişime kapalıdır (`RESTRICTED` / `OFFICIAL_METADATA_ONLY`).
- Doğrulama bölümlendirmesi FL-1'de 6 ayrı role (Training / Model Selection / Calibration / Threshold Selection / Frozen Final Test / Unseen-Basin Evaluation) rafine edilmiştir.
