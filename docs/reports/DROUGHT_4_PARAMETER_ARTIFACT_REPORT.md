# AFET360 — DROUGHT-4 Parametre Artifact ve Provenance Raporu

**Faz:** DROUGHT-4  
**Tarih:** 2026-12-24  
**Birincil Kök Bölgesi Baseline:** `ERA5_LAND_MONTHLY_SSMI_ROOTZONE_1991_2020_V1`  
**Genel Sistem Baseline Freeze:** `global_system_baseline_frozen = false`  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

---

## 1. Yedi Ayrı Hash ile Sızıntısız Provenance Zinciri

| Artifact / Girdi Bileşeni | SHA-256 Hash | Kapsam |
|---|---|---|
| `reference_input_manifest_sha256` | `5c88dab693941c4d4dc2a04c2f41f1e56ff04ef99538d1754d3cd1a60a9fb436` | Yalnızca 1989–2020 (warm-up + referans) Grup C paketleri |
| `evaluation_input_manifest_sha256` | `bd29d855d28b9799b0f0d54fc4d63ed17196a219cf2a93c43555bcad4ee07e78` | 2021–2025 değerlendirme Grup C paketi |
| `method_artifact_sha256` | `46225ad7613fecf006c684f4edec24138a82901cab792a6d4ec26b10b1345e96` | Yöntem kodu, Gringorten formülü, kök bölgesi ağırlıkları (`0.07/0.21/0.72`) ve grid fingerprint |
| `canonical_parameter_content_sha256` | `a2170a18105339ec452d36a65a2bc88bbca2f27c1f88cff3b19f49fc79aa5a98` | Yalnızca 1991–2020 sıralı ampirik referans dizileri (`ref_sorted`, `n_valid`, `fit_valid`) |
| `fitted_parameter_npz_file_sha256` | `df302d1e58bbca4df55a5af485a446055d90c7698286ed77ad8ed15dfb97f15b` | `.local/research/drought/dr4/era5_land_ssmi_rootzone_1991_2020_v1_params.npz` dosya hash'i |
| `evaluation_result_only_sha256` | `4d4a8359354cd493d566beb5fdeb6e4eadebe4bc04a2eb7f3ec762142c05343b` | Yalnızca 2021–2025 değerlendirme sonuçları `.npz` hash'i |
| `combined_archive_sha256` | `6353702ac73270f39d1a259b0ca975f953e7aabb437c97b6606bb0988b25d5ab` | Tam 444 aylık birleşik arşiv `.npz` hash'i |
