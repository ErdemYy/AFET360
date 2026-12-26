# AFET360 — DROUGHT-7 Ulusal Bileşik Kuraklık Durumu ve Uyum/Uyumsuzluk Raporu

- **Sessiz Yeniden Ağırlıklandırma:** Yasak (`silent_reweighting_applied=false`). Eksik gösterge durumunda `INCOMPLETE_INDICATOR_SET` döner.
- **Referans (1991–2020) ve Değerlendirme (2021–2025) Ayrımı:** Korundu.

| Pencere | Üçlü Bileşik (Ref) | Üçlü Bileşik (Eval) | İkili Bileşik (Eval) | Sıcak-Kurak (Eval) | SPI–SPEI Ayrışması (Eval) | Aralık 2025 Durumu |
|---|---|---|---|---|---|---|
| `W1` | `4/360` | `5/60` | `10/60` | `15/60` | `4/60` | `HOT_NON_DROUGHT` |
| `W3` | `10/360` | `6/60` | `12/60` | `15/60` | `4/60` | `DUAL_COMPOUND_DROUGHT_HOT` |
| `W6` | `11/360` | `13/60` | `11/60` | `12/60` | `6/60` | `TRIPLE_COMPOUND_DROUGHT_HOT` |
| `W12` | `13/360` | `14/60` | `11/60` | `15/60` | `3/60` | `TRIPLE_COMPOUND_DROUGHT_HOT` |

### Çiftler Arası Korelasyon (Ref 1991–2020 / Eval 2021–2025)

| Pencere | SPI–SPEI | SPEI–SSMI | SPEI–SRI | SSMI–SRI |
|---|---|---|---|---|
| `W1` | `0.9786` / `0.965` | `0.4631` / `0.3543` | `0.4983` / `0.3752` | `0.7899` / `0.635` |
| `W3` | `0.9835` / `0.9688` | `0.6348` / `0.557` | `0.5982` / `0.4784` | `0.8025` / `0.7111` |
| `W6` | `0.9761` / `0.9723` | `0.7512` / `0.7566` | `0.6582` / `0.5789` | `0.7822` / `0.7655` |
| `W12` | `0.9682` / `0.982` | `0.8185` / `0.8024` | `0.6469` / `0.4225` | `0.7635` / `0.6983` |
