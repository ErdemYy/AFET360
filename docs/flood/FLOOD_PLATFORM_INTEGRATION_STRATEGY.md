# AFET360 — Platform Entegrasyon Stratejisi ve Dal Uzlaştırma Planı

**Sürüm:** 1.0 (Phase FL-0)  
**Tarih:** 12 Aralık 2026

---

## 1. Seçilen Entegrasyon Tabanı ve Gerekçesi

- **Seçilen Taban (Base Branch / Commit):** `main` — Exact SHA: `01c7b99b243de47cac9e4471cf4b19e30781a492` (`Merge pull request #5 from ErdemYy/antigravity/phase-3c-terrain-frontend`).
- **Yeni İzole Worktree:** `C:\Users\Erdem\Documents\AFET360-Flood`
- **Yeni Dal:** `antigravity/flood-fl0-foundation`
- **Seçim Gerekçesi:**
  1. `main` (`01c7b99b`), kullanıcı tarafından kabul edilip birleştirilmiş en güncel kararlı platform çekirdeğidir (Phase 0–3C: Core Platform, Real Data Sources, Geospatial Foundation, Professional Map, 3D Terrain Backend & Frontend).
  2. `main` üzerinden dallanmak; henüz birleştirilmemiş olan PR #6 (`antigravity/phase-4a-wildfire-historical-data`, `1e1ebc86`), PR #7 (`antigravity/earthquake-eq0-foundation`, `0b73b711`), PR #8 (`antigravity/wf-4b-prep-dataset-foundation`, `b1e6f272`) ve PR #9 (`antigravity/wf-4a-cloud-acquisition`, `1a6285df`) değişikliklerinin istenmeden sel modülüne taşınmasını kesin olarak engeller.
  3. Deprem modülü (PR #7) ile aynı temiz taban stratejisini izleyerek gelecekteki çoklu-modül entegrasyonunu öngörülebilir kılar.

---

## 2. Korunan Mevcut Worktree'ler ve Taslak PR'lar (12 Aralık 2026 Doğrulaması)

| Worktree Dizini | Dal | Doğrulanan HEAD SHA | PR # | Durum |
| --- | --- | --- | --- | --- |
| `C:\Users\Erdem\Documents\AFET360` | `antigravity/phase-4a-wildfire-historical-data` | `1e1ebc86f81323be3bbf34cec68152c8549d724e` | PR #6 (Draft) | Korundu, dokunulmadı |
| `C:\Users\Erdem\Documents\AFET360-Earthquake` | `antigravity/earthquake-eq0-foundation` | `0b73b711016fd99483de24836abb0ea8c3161784` | PR #7 (Draft) | Korundu, dokunulmadı |
| `C:\Users\Erdem\Documents\AFET360-WildfireML` | `antigravity/wf-4b-prep-dataset-foundation` | `b1e6f272a80850e2f4f64af3a837181d5b0c996c` | PR #8 (Draft) | Korundu, dokunulmadı |
| `C:\Users\Erdem\Documents\AFET360-CloudAcquisition` | `antigravity/wf-4a-cloud-acquisition` | `1a6285dfb4a27319dd1e2570e431a287dd841cd5` | PR #9 (Draft) | Korundu, dokunulmadı |
| `C:\Users\Erdem\Documents\AFET360-Flood` *(Yeni)* | `antigravity/flood-fl0-foundation` | *(FL-0 commit sonrası güncellenir)* | *(Yeni Draft PR)* | Aktif FL-0 |

---

## 3. Beklenen Gelecek Birleştirme (Merge) Çakışma Haritası

İleride PR #6, PR #7, PR #8, PR #9 ve Sel PR'ı ayrı bir kontrollü platform entegrasyon fazında birleştirilirken çakışma beklenen ortak dosyalar önceden belirlenmiştir:

| Ortak Dosya | Çakışma Nedeni | Uzlaştırma Stratejisi |
| --- | --- | --- |
| `docs/PROJECT_STATUS.md` | Her modül kendi faz satırlarını günceller | Birleştirme sırasında tüm modül satırları kronolojik/modül bazlı birleştirilir |
| `docs/AGENT_HANDOFF.md` | Her modül kendi devir teslim bölümünü ekler | Modül bazlı bölümler (`WILDFIRE`, `EARTHQUAKE`, `FLOOD`) korunarak birleştirilir |
| `.graphifyignore` | Her modül kendi doküman/kod izin listesini ekler | İzin listesi blokları birleştirilir ve ortak `graphify-out/` yeniden üretilir |
| `docs/adr/README.md` | Yeni ADR kayıtları (`0011–0013`) | ADR indeks tablosu birleştirilir (diğer dallarda `0011+` olmadığı doğrulanmıştır) |
| `pnpm-workspace.yaml` & `pnpm-lock.yaml` | PR #6'da `pnpm-audit` güvenlik override'ı var, `main`'de yok | PR #6'daki scoped `overrides` platform entegrasyonunda `main`'e alınır |
| `apps/api/afet360_api/main.py` *(FL-8'de)* | Yeni router kaydı (`flood_router`) | Tek satırlık router bağlama; izole paket sayesinde kod çakışması sıfır |
| `infrastructure/alembic/versions/` *(FL-1/8'de)* | Çoklu dal migration dallanması | Tek bir `alembic merge heads` revizyonu ile deterministik birleştirme |

---

## 4. Çakışmasız İzolasyon Kuralları

- Tüm sel belgeleri `docs/flood/` altında, FL-0 raporu `docs/reports/FL_0_FOUNDATION_REPORT.md` altında tutulur.
- Mevcut `apps/`, `packages/`, `infrastructure/`, `scripts/` ve `tests/` dosyalarına FL-0'da dokunulmaz.
- `main` dalına merge yapılmaz; yalnızca yeni `antigravity/flood-fl0-foundation` dalı push edilip taslak PR açılır.
