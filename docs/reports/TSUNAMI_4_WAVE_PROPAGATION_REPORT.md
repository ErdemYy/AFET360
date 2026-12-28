# AFET360 — TSUNAMI-4 Fiziksel Dalga Yayılımı Araştırma Raporu (`TSUNAMI_4_WAVE_PROPAGATION_REPORT.md`)

**Tarih:** 28 Aralık 2026 · **Faz:** `TSUNAMI-4` · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`
**Çözücüler:** `afet360_lswe_staggered_fd_v1` (2B Lineer Sığ Su Referans Motoru) + `bathymetry_travel_time_dijkstra_v1` (Kinematik Seyahat Süresi) · Harici AMR/nonlineer çözücüler (GeoClaw/COMCOT/TsunAWI): `DYNAMIC_SOLVER_NOT_RUN`
**Bilimsel Statü:** `MODEL_NOT_TRAINED` · `validated_wave_propagation=false` · `validated_arrival_time_prediction=false` · `official_tsunami_warning=false`

## 1. Sayısal Doğrulama Benchmark Sonuçları (`7/7 Nicel PASS + 1 Açık Sınırlama`)

1. `constant_depth_propagation`: **PASS** (`c = sqrt(gH)` faz hızı hatası `< %5`)
2. `variable_depth_shoaling`: **PASS** (Green yasası sığlaşma genlik artışı doğrulandı)
3. `conservation_of_mass`: **PASS** (kapalı havza hacim korunumu `< 1e-10`)
4. `lake_at_rest`: **PASS** (değişken batimetri üzerinde durgun göl dengesi `< 1e-14 m`)
5. `courant_cfl_stability`: **PASS** (`CFL <= 0,707`, `CONVERGED_STABLE`)
6. `boundary_reflection_sponge_damping`: **PASS** (açık sınır sünger sönümlemesi enerjiyi `< 0,7x` düşürdü)
7. `grid_convergence`: **PASS** (2 km → 1 km ızgara yakınsaması doğrulandı)
8. `wet_dry_and_nthmp_readiness`: **`LIMITATION_DISCLOSED`** (`wet_dry_supported_in_lswe=false`, `operational_turkey_validation=false`).

## 2. Gerçek GEBCO_2020 Tarihsel ve Koşullu Pilot Simülasyonlar (`5/5 CONVERGED_STABLE`)

| Pilot ID | Tür | Havza | `dt` (s) | `CFL` | Maks. Genlik (m) | Min. Anomali (m) | Durum |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| `pilot_2020_samos_np1` | Tarihsel Pilot | Ege | 2,8251 | 0,4060 | 1,5339 | -1,4835 | `CONVERGED_STABLE` |
| `pilot_2020_samos_np2` | Tarihsel Pilot | Ege | 2,8251 | 0,4060 | 1,5911 | -1,5436 | `CONVERGED_STABLE` |
| `pilot_2017_bodrum_np1` | Tarihsel Pilot | Ege | 1,4269 | 0,4079 | 0,6284 | -0,4832 | `CONVERGED_STABLE` |
| `pilot_2017_bodrum_np2` | Tarihsel Pilot | Ege | 1,4269 | 0,4079 | 0,8209 | -0,6617 | `CONVERGED_STABLE` |
| `pilot_marmara_conditional_mw72_research` | Koşullu Araştırma (Tahmin DEĞİL) | Marmara | 1,9983 | 0,3999 | 1,0365 | -0,9349 | `CONVERGED_STABLE` |

- **Bölgesel seyahat süresi altyapısı:** Yalnız geçerli su hücreleri (`H >= 1 m`); kara hücreleri kesin engeldir, bağlantısız su hücreleri `NaN` (`0,0` değil). Kinematik seyahat süresi hidrodinamik simülasyon veya erken uyarı değildir.
- **Karadeniz & Doğu Akdeniz:** Domain batimetrisi hazır ancak doğrulanmış pilot simülasyon henüz çalıştırılmadı (Karadeniz denizaltı heyelanı kaynak parametreleri eksik).

## 3. Altyapı ve Kaynak Kullanımı

- **Ek Dış Transfer:** **`0 B`** · **Peak OS RSS:** **`93,02 MiB`** · **Süre:** `6,09 s` · **Master SHA-256:** `55a758325b94c5e77a47ecd9437dffaca4c5b576a14b11b7fe73b8c34341e90d`
- **Migration:** `ts_0006_ts4_wave_propagation` (`40` tsunami tablosu, `0 BYTEA`, `afet360_app` SELECT-only)
- **API:** **`44`** salt okunur GET endpoint (`+6` yeni) · **Frontend (`apps/web/`):** `0` değişiklik.
