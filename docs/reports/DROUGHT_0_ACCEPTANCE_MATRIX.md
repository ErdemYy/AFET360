# AFET360 DROUGHT-0 — Kabul ve Doğrulama Matrisi

**Statü:** `REVIEW_REQUIRED_WITH_LIMITATIONS` (kullanıcı açık onayı olmadan `ACCEPTED`/`CLOSED`/`FROZEN` ilan edilmez).

| # | Kriter | Hedef / Kapı | Gerçek Sonuç | Durum |
|---|---|---|---|---|
| 1 | Worktree & Branch İzolasyonu | `AFET360-Drought-Foundation` / `antigravity/drought-dr0-foundation` (base = MET-9R `209b0663`) | Oluşturuldu; diğer 20+ worktree/PR korundu | PASS |
| 2 | Frontend Freeze | `apps/web/` = 0 değişiklik | `0` dosya değiştirildi | PASS |
| 3 | 12 Kavramlı Kuraklık Taksonomisi | 12 fiziksel kavram + çapraz kanıt yasağı | 12/12 `taxonomy.py` + test | PASS |
| 4 | 30 Fail-Closed Kaynak Sicili (A–E) | Lisans, Türkiye kapsamı, CDI upstream, fail-closed | 30/30 `source_registry.py`, MGM/DSİ/GRDC engelli | PASS |
| 5 | 37 Değişkenli Sicil | ET0≠PET≠AET, TWSA≠GW, Alan≠Hacim, SNWD≠SWE, NaN/Inf ret | 37/37 `variable_registry.py` + test | PASS |
| 6 | 14 Typed Contract + SPI/SPEI + Flash/Compound | Yeterlilik kapıları, fitting/eval ayrımı, çoklu flash tanımı | `contracts.py` + test | PASS |
| 7 | Additive Migration `dr_0001_foundation` | `down_revision=met_0009_verification`, `drought` şeması, 12 tablo, BYTEA yok, SELECT-only | `dr_0001_foundation.{py,sql}` + `quality_recovery.py` | PASS |
| 8 | 13 Salt Okunur API (`/api/v1/drought/*`) | `CONNECTED_EMPTY`, `503`, pagination, timeout, dürüstlük bayrakları | 13/13 endpoint test edildi | PASS |
| 9 | Transfer & Donanım Bütçesi | DROUGHT-0 `<= 25 MiB`, CPU-only, `<= 2` thread, RSS `<= 2 GiB` | `0 B` yeni dış transfer | PASS |
| 10 | Bilimsel Sınırlar | `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `baseline_frozen=false`, resmî ilan=`false` | Tümü API ve DB kısıtlarıyla zorunlu | PASS |
| 11 | Güvenlik Politikası | `pnpm-workspace.yaml`, `pnpm-lock.yaml`, `quality_security.py` gevşetilmedi | `0` gevşetme | PASS |
| 12 | Graphify Tek-Graf Politikası | Yeni bağımsız graf yok | `NOT_RUN` (kapsam korunur) | PASS |
