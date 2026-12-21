# DROUGHT-2R — Gerçek SPI Parametre Artifact ve Baseline Revision V2 Raporu

- **Aktif Baseline Revision:** `ERA5_LAND_MONTHLY_PRCP_1991_2020_V2`
- **Geçersiz Kılınan Önceki Revision:** `ERA5_LAND_MONTHLY_PRCP_1991_2020_V1` (`SUPERSEDED_BY_DATA_REPAIR`, silinmeden tarihsel kayıt olarak korundu)
- **Yöntem Sürümü:** `wmo_spi_gamma_mle_mixed_q_v2.0`
- **Genel Sistem Durumu:** `global_system_baseline_frozen = false`, `met3_daily_era5_merged = false`

## 1. Gerçek Yeniden Kullanılabilir Parametre Artifact'ı (Yalnız Referans Verisi)
Önceki V1 artifact'ı yalnızca sonuç özeti hash'i içeriyordu. V2 artifact'ı (`.local/research/drought/dr2r/era5_land_prcp_1991_2020_v2_fitted_parameters.npz`) her `window × calendar_month × eligible_cell` (`6 × 12 × 8.258 = 594.576` fit) için gerçek sayısal dizileri saklar:
`shape_alpha`, `scale_beta`, `zero_probability_q`, `n_total`, `n_positive`, `n_zero`, `fit_converged`, `iterations`, `final_residual`.

## 2. Dört Ayrı Deterministik Kimlik (Sızıntısız Hash Ayrımı)

| Kimlik | SHA-256 | Bağımlılık |
| --- | --- | --- |
| `reference_input_manifest_sha256` | `76b0d0a6c7697257124d7dae65d312d47ce4f6c817901c6ff680014e92dcecf7` | Yalnız 1989–2020 (warm-up + ref) dosyaları |
| `fitted_parameter_artifact_sha256` | `5e6394bf6d03e16ca5155d6c89766b697df8b23bcb395fadcacb39810075720a` | Yalnız referans dizileri & fit parametreleri (`2021–2025` DAHİL DEĞİL) |
| `fitted_parameter_file_sha256` | `586c6d6062c140c7a038a3c41f334107deaeed96278d6720eae85675ae60484f` | `.npz` parametre arşivi dosya özeti |
| `evaluation_input_manifest_sha256` | `c6f2c1cfd312ef7b7c81bfc9cc51c52790cde42b37b14c7894c9ee8d3c1a0016` | 2021–2025 orijinal + 3 onarım dosyası |
| `evaluation_result_artifact_sha256` | `2a6ab492c8c35905c624add143c4f101d414f3c14a6eb6d37829765c9fb99b6b` | `era5_land_turkiye_spi_v2_repaired_1989_2025.npz` |

- `test_dr2r_gamma_convergence_cdf_nan_split_clipping_and_reference_hash_isolation()` testi, 2021–2025 değerlendirme verisi değiştirildiğinde `fitted_parameter_artifact_sha256`'nın **bit-birebir sabit kaldığını** doğrulamıştır.
