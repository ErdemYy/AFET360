# Yerel kalite kapıları

| Profil | Kapsam |
| --- | --- |
| Quick | Ruff, kapsamlı mypy, backend DB dışı Pytest, Pydantic/JSON/TS drift, uv lock, ESLint, frontend strict TypeScript ve Vitest |
| Integration | Tam backend Pytest ve iki izole DB paketi, bilimsel üretim kontrolü, migration drift, gerçek worker/scheduler ve yedekleme provası |
| Security | Gitleaks geçmiş ve çalışma ağacı, bilinen yerel sır eşleşmesi, uv/OSV, pnpm ve actionlint |
| Full | Dört grup ve ek olarak production Next.js build ile Playwright regresyonu. Her adım bir kez seçilir. |

```powershell
.\scripts\afet360.ps1 verify -Profile Quick
.\scripts\afet360.ps1 verify -Profile Integration
.\scripts\afet360.ps1 verify -Profile Security
.\scripts\afet360.ps1 verify -Profile Full -OutputDirectory .local/phase-1d-review
```

Linux eşdeğeri `.venv/bin/python -B -m scripts.quality Full`. Integration ve Full için Docker DB sağlıklı, migration head’de ve ayrı worker login hazır olmalı. Full Windows’ta Edge ve Linux’ta yüklü Chromium kullanır. Next üretim çıktısı `.next/quality` altına gider. Playwright API, Next ve localhost bağlantı röleleriyle ayrı bir fixture DB kullanır. Uygulamanın kullanıcıya açık geliştirme API, web ve DB bağlantıları test tarafından kesilmez.

Kapı her adımın süresini ve çıkışını kaydeder. FAIL öncelikli çıkış kodudur, sadece engel varsa 2 döner. Profil dışı adımlar NOT_RUN. Komut çıktıları ve ayrıntılı JUnit yerel `.local` dizininde kalır. `results.json` test sayıları ve özet kanıtla saklanabilir. Aynı çıktı dizini yeniden kullanılmaz.

Ruff lint tüm backend, test, script ve Alembic kapsamını denetler. Formatter başlangıçta 36 eski dosyada fark buldu. Format kapısı bu fazdaki üç kalite modülü, API sınırı ve güncellenen API testini kapsar. Geçmiş bilimsel ve operasyonel modüller sonraki ayrı biçimlendirme çalışmasına kalır. [Test stratejisi](TEST_STRATEGY.md)
