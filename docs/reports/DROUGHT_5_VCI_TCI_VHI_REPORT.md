# AFET360 — DROUGHT-5 VCI, TCI ve Keşifsel VHI (`alpha=0.5`) Raporu

- **Metodoloji:** Kogan (1995) VCI, TCI (Gündüz ve Gece ayrı) ve keşifsel `VHI = 0.5 * VCI + 0.5 * TCI`.
- **Eksik Bileşen Kuralı:** VCI veya TCI eksikse VHI `NULL` döner (asla 50 veya 0 yerine koymaz).
- **Enerji-Kısıtlı Bölge Uyarısı:** Kış/kar/bulut ve nemli Karadeniz (Rize) koşullarında VHI su kuraklığı olarak yorumlanmaz.

| Dönem | VCI (Ham) | VCI (0–100) | TCI Gündüz (0–100) | VHI Gündüz (`alpha=0.5`) | Araştırma Şiddet Sınıfı |
|---|---|---|---|---|---|
| `2021-05` | 28.66 | 28.66 | 22.97 | 25.81 | `MODERATE_VEGETATION_STRESS_RESEARCH` |
| `2022-05` | 38.24 | 38.24 | 64.74 | 51.49 | `NO_VEGETATION_STRESS_RESEARCH` |
| `2023-05` | 24.81 | 24.81 | 65.63 | 45.22 | `NO_VEGETATION_STRESS_RESEARCH` |
| `2024-05` | 14.59 | 14.59 | 63.88 | 39.24 | `MILD_VEGETATION_STRESS_RESEARCH` |
| `2025-05` | 2.97 | 2.97 | 49.53 | 26.25 | `MODERATE_VEGETATION_STRESS_RESEARCH` |
| `2021-07` | 68.28 | 68.28 | 18.06 | 43.17 | `NO_VEGETATION_STRESS_RESEARCH` |
| `2022-07` | 83.15 | 83.15 | 83.69 | 83.42 | `NO_VEGETATION_STRESS_RESEARCH` |
| `2023-07` | 62.51 | 62.51 | 67.15 | 64.83 | `NO_VEGETATION_STRESS_RESEARCH` |
| `2024-07` | 41.94 | 41.94 | 50.36 | 46.15 | `NO_VEGETATION_STRESS_RESEARCH` |
| `2025-07` | 9.64 | 9.64 | 93.25 | 51.44 | `NO_VEGETATION_STRESS_RESEARCH` |
