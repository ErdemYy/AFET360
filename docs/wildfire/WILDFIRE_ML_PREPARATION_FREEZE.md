# AFET360 — Wildfire ML Hazırlık Altyapısı Nihai Dondurma Belgesi (`ML_PREPARATION_FREEZE`)

- **Durum:** **`ML_PREPARATION_FREEZE`** (`WF-4B-PREP = ACCEPTED/CLOSED`, `WF-4C-PREP = ACCEPTED/CLOSED`, `WF-4D-PREP = ACCEPTED/CLOSED`)
- **Çalışma ağacı:** `C:\Users\Erdem\Documents\AFET360-WildfireML`
- **Branch / Staged Draft PR:** `antigravity/wf-4b-prep-dataset-foundation` / PR `#8` (Base: `antigravity/phase-4a-wildfire-historical-data`)
- **Önceki Yeşil Review CI:** `46171695834` (`19/19 PASS`, `246/246 pytest`, strict `mypy PASS`, `12/12 vitest`, `3/3 playwright`, `gitleaks/uv-audit/pnpm-audit PASS`)
- **Merge Politikası:** PR `#8` ne `main`'e ne de wildfire acquisition dalına bu aşamada merge edilmez; yeni bulut veri edinim geliştirmeleri (`WF-4A-CLOUD-PREP`) ayrı çalışma ağacı ve ayrı Draft PR üzerinden yürütülür.

## 1. Dondurulan Üç Hazırlık Fazı Özeti

| Faz | Durum | Kapanış Kanıtı | Temel Kapsam |
| --- | --- | --- | --- |
| **WF-4B-PREP** | `ACCEPTED / CLOSED` | `e9de47b41a2dcb036b8549ca68b098dd692ad14b`, CI `46164369242` (`19/19 PASS`) | 46 özellik, 11 sızıntı kuralı, 13+1 hazırlık kapısı, kronolojik/mekânsal split + purge, `build-real` fail-closed (`exit 2`) |
| **WF-4C-PREP** | `ACCEPTED / CLOSED` | `fa1d19de9a9243e647d13a5bb3763c628aff6d9b`, CI `46167032762` (`19/19 PASS`) | İzole `.venv`, 5 CPU adaptörü (sıfır `pickle`), `TrainingOnlyPreprocessor`, 5/5 artefakt round-trip (`0.0` fark), `train-real` fail-closed (`exit 2`) |
| **WF-4D-PREP** | `ACCEPTED / CLOSED` | CI `46171695834` (`19/19 PASS`) + bu final closure commit'i | 5-bölüm değerlendirme, sklearn-pariteli ($\le 10^{-8}$) metrikler, Platt/Isotonic + Reliability (Wilson %95 GA), 5 eşik politikası, eşleştirilmiş blok bootstrap, olay düzeyi, Risk–Coverage, atomik kalıcı `TestFreezeRegistry`, `evaluate-real` fail-closed (`exit 2`) |

## 2. Final Kapanış Denetiminde Çözülen Bulgular

1. **Kabul Matrisi Madde 44:** `WF_4D_PREP_ACCEPTANCE_MATRIX.md` içinde `PENDING_CI` kaydı gerçek CI `46171695834` (`7d3605df57293e284d7af28032747f2ef2440495`, `19/19 PASS`) ile `PASS` olarak kapatıldı.
2. **Onaylı Bilimsel Grid Kapsamı Düzeltmesi:** `WILDFIRE_REAL_EXPERIMENT_HANDOFF.md`, `WILDFIRE_BLOCK_BOOTSTRAP_METHOD.md` ve `WILDFIRE_EVENT_LEVEL_EVALUATION.md` içindeki hatalı `1 km` ifadeleri onaylı bilimsel kapsama (**Muğla AOI v1, `EPSG:32635`, `229` adet `10 km` primary ve `813` adet `5 km` sensitivity grid hücresi, `24/48/72` saat ufuk**) göre düzeltildi.
3. **Kalıcı Atomik `TestFreezeRegistry`:** Gerçek held-out test tek-kullanım kilidi yalnızca bellek içi olmaktan çıkarılarak atomik JSON defter (`tmp -> fsync -> os.replace`), çapraz-süreç kilit dosyası (`O_CREAT | O_EXCL`), snapshot-tabanlı gerçek test kilidi (`dataset_checksum:sample_identity_checksum:horizon`) ve kesintili değerlendirme (`in_progress`) korumasıyla sertleştirildi; alt-süreç yeniden başlatma dahil 7 senaryo `tmp_path` üzerinde doğrulandı.
4. **Bilimsel Değerlendirme Sınırları Korundu:** Sentetik v3 verisinde `CLIMATOLOGY_BASELINE` modelinin AP açısından diğer modelleri geçtiği sonucu değiştirilmedi; bloklar arası kalan bağımlılık, küme etkisi ve geçersiz bootstrap tekrar muhasebesi `WILDFIRE_BLOCK_BOOTSTRAP_METHOD.md` içine işlendi; kalibrasyon seçiminde `HELD_OUT_TEST` kullanılmadığı korundu.

## 3. Dondurma Sonrası Korunan Sınırlar

- Gerçek Wildfire Phase 4B: **`NOT_STARTED`**
- Gerçek model eğitimi / değerlendirmesi: **`0` / `0`**
- Gerçek negatif eğitim etiketi / araştırma tahmini: **`0` / `0`**
- Otomatik dış veri toplama: **`DISABLED`**
- Frontend (`apps/web/`): **`0` değişiklik**
- Earthquake EQ-0–EQ-7R: **`ACCEPTED / CLOSED`**, EQ-8: **`NOT_STARTED — DEFERRED_UNTIL_USER_CODEX_APPROVAL`**
