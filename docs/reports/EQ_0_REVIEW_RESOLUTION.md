# AFET360 Deprem Modülü — EQ-0 Review Çözüm Raporu (Gitleaks Güvenlik Kapısı)

**Tarih:** 27 Kasım 2026  
**İzole Branch:** `antigravity/earthquake-eq0-foundation`  
**PR:** https://github.com/ErdemYy/AFET360/pull/7  
**Önceki Review CI (EQ-0):** `46023896449` (`18/19 PASS`, `1 FAIL: gitleaks`)

---

## 1. Gerçek Gitleaks Bulgusu Denetimi (7 Adım)

1. **Redacted Fingerprintler (`gitleaks 8.30.0 --redact=100`):**
   - `806e8286e38c9b893eff4cf7ecbcef39458d754d:apps/api/afet360_api/wildfire/package_runner.py:generic-api-key:779`
   - `806e8286e38c9b893eff4cf7ecbcef39458d754d:apps/api/afet360_api/wildfire/package_runner.py:generic-api-key:782`
2. **İlgili Commit ve Branch:** `806e8286e38c9b893eff4cf7ecbcef39458d754d`, yalnızca `antigravity/phase-4a-wildfire-historical-data` dalındadır; kabul edilmiş `main` (`01c7b99`) ve `antigravity/earthquake-eq0-foundation` geçmişinde bu dosya bulunmaz.
3. **Sınıflandırma (`CONFIRMED_FALSE_POSITIVE`):** `git show` ile salt okunur denetimde her iki satırın gerçek bir credential/literal değil, Python anahtar kelime değişken aktarımı (`bearer_token=earthdata_token`) olduğu doğrulandı. Gerçek sır değeri bulunmamaktadır.
4. **EQ-0 Diff Taraması:** `0` bulgu.
5. **EQ-0 Branch History (`01c7b99..HEAD`) Taraması:** `gitleaks git` `exit=0`, `0` bulgu.
6. **Repository-Wide (`--log-opts=--all`) Taraması:** Toplam 40 ham eşleşme (38 doğrulanmış SHA-256 manifest hash'i + yalnızca yukarıdaki 2 yanlış pozitif).
7. **Önceki Kabul Edilmiş Commit'lerle Karşılaştırma:** `scripts/quality_security.py`, `gitleaks git --log-opts=--all` kullandığı için CI tüm remote branch geçmişini tarar; önceden yalnızca `verified_integrity_finding` ile doğrulanmış SHA-256 manifest hash'leri filtrelenmekteydi.

## 2. Uygulanan En Dar Kapsamlı Güvenlik Düzeltmesi

- `scripts/quality_security.py` içinde `verified_benign_identifier_finding` eklendi:
  - Yalnızca `mode == "git"`, `RuleID == "generic-api-key"` ve yukarıdaki **tam 2 commit-pinned fingerprint** eşleştiğinde çalışır.
  - İlgili commit ve satırı `git show` ile yeniden okuyarak tırnaksız `bearer_token=earthdata_token` değişken aktarımını doğrular; tırnaklı string literal (`"..."` / `'...'`) içeren hiçbir satırı asla bastırmaz.
- `generic-api-key` kuralı kapatılmadı, `wildfire/` dizini allowlist'e alınmadı, `dir` modu veya gelecekteki commit taraması daraltılmadı, ana wildfire worktree ve PR #6'ya dokunulmadı.
- **Offline Regresyon Testi:** `tests/api/test_security_gate.py` gerçek/sentetik tırnaklı secret literal'larının, `dir` modunun, başka kuralların ve başka commit'lerin asla bastırılmadığını doğrular.
- **Diğer Modüllere Etkisi:** Yalnızca tarihsel `806e8286` commit'indeki 2 doğrulanmış yanlış pozitif satır için geçerlidir; tüm diğer dosyalar, branch'ler, çalışma ağacı taramaları ve gerçek secret kuralları aynen etkindir.
