# Bilimsel Python ve TypeScript sözleşmeleri

Pydantic modelleri alan adları, nullability, enum ve doğrulama için tek kaynak. `scripts/generate_science_contracts.py`, JSON Schema 2020-12 ve TypeScript tanımını `packages/contracts` altında deterministik üretir. JSON'da `x-contracts` dış tipler için `$defs` kayıtlarına referans verir. TypeScript UUID ve offsetli tarihleri string, ufukları `24 | 48 | 72`, GeoJSON konumlarını iki elemanlı readonly tuple, sayısal sonucu nullable taşır. Varsayılanlı alanlar girdi sözleşmesinde opsiyoneldir. İş kuralları, tarih/UUID biçimi, aralık ve geometri doğrulaması Python ve uygun noktalarda PostgreSQL'dedir.

```powershell
./.venv/Scripts/python.exe scripts/generate_science_contracts.py
./.venv/Scripts/python.exe scripts/generate_science_contracts.py --check
./.tools/node/node-v24.22.3-win-x64/node.exe apps/web/node_modules/typescript/bin/tsc --noEmit --strict tests/contracts/scientific.type-test.ts
```

Enum oluşturma işlemi manuel kopyalama gerektirmez. Drift denetimi üretilen dosyaların byte içeriğini karşılaştırır. TS fixture pozitif örneği ve geçersiz ufuk, koordinat sayısı ile etiketin derleyici tarafından reddini doğrular. Semantik kırılma API/contract sürümü ve gerektiğinde migration gerektirir.

Bilimsel modeller servis içi kullanım içindir. Phase 1A HTTP sağlık, readiness, system info ve capabilities sözleşmeleri yürürlüktedir. Bilimsel veri için yeni HTTP endpoint, genel CRUD veya arayüz kabiliyeti eklenmedi. `OfficialAlert`, `ResearchAdvisory` ve `SimulationRun` ayrı sabit kanıt türlerine sahiptir. [Fiziksel şema](DATABASE_SCHEMA.md) · [Bilimsel sözleşmeler](DATA_CONTRACTS.md)
