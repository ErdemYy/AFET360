# AFET360 — DROUGHT-9R Ensemble Roster ve Metrik QA Raporu

- **Roster Korumaları:** `expected_member_ids` kimlik kümesi doğrulaması, beklenen sayıdan fazla üye reddi, beklenmeyen üye ID reddi, sonlu olmayan eşik reddi, `n=1` -> `ensemble_std = NULL`.
- **Metrik Sertleştirmeleri:** Tie-aware rank histogram, takvim ayına özgü Brier referansı, gerçek CRP Skill Score (`CRPSS`), `[0, 1]` dışı olasılık reddi.
