# AFET360 — WF-4A-CLOUD-PILOT-ENABLEMENT Teknik Raporu

**Tarih:** 2026-12-01  
**Aktif Ajan:** Google Antigravity  
**Worktree / Branch:** `C:\Users\Erdem\Documents\AFET360-CloudAcquisition` / `antigravity/wf-4a-cloud-acquisition` (Draft PR `#9`)  
**Önceki Faz Kapanışı:** `WF-4A-CLOUD-PREP` → `ACCEPTED / CLOSED` (Review CI `46174811239`, `19/19 PASS`, `206/206 pytest`, strict `mypy PASS`, `gitleaks 0`).  
**Bu Görev Durumu:** `WF-4A-CLOUD-PILOT-ENABLEMENT` → `REVIEW_REQUIRED` (`Cloud Real Pilot: READY_FOR_USER_EXECUTION`, `Cloud Real Pilot Executed: false`, canlı Google Colab çalıştırması `NOT_RUN`).

---

## 1. Çözülen Temel Eksik

`WF-4A-CLOUD-PREP` aşamasında `scripts/wildfire_cloud_acquire.py` yalnızca sentetik fixture üretiyordu (`APPROVED_REAL_PILOT` fail-closed engelliydi). Bu görevde, sınırsız toplu edinim engeli korunarak, **yalnızca kullanıcı onaylı, küçük, sabit bütçeli bir gerçek Google Colab NASA VIIRS pilotu** için tam bilimsel yürütme, aktarım muhasebesi, checkpoint/resume, işlenmiş paket dışa aktarımı ve yerel karantina doğrulama yolu eklendi.

## 2. Seçilen Gerçek `pkg-04` Pilot Planı (`scripts/pilot_plans/pkg-04-pilot-s001.json`)

Küçük salt-okunur NASA CMR metadata sorgusu (`< 100 KiB`) ile `2021-05-01` tarihinden (yerel 15–18 Temmuz 2021 pilotuyla **0 çakışma**) 5 gerçek Muğla AOI v1 (%100 çakışmalı) VIIRS çifti sabitlendi:

| # | Pair Key | Platform | Ürünler | Gece/Gündüz | Fire (MiB) | Geo (MiB) |
|---|---|---|---|---|---:|---:|
| 1 | `Suomi-NPP_20210501T003000.000Z` | Suomi-NPP | `VNP14IMG` + `VNP03IMG` | NIGHT | 0.945 | 170.056 |
| 2 | `Suomi-NPP_20210501T100600.000Z` | Suomi-NPP | `VNP14IMG` + `VNP03IMG` | DAY | 2.744 | 173.927 |
| 3 | `NOAA-20_20210501T110000.000Z` | NOAA-20 | `VJ114IMG` + `VJ103IMG` | DAY | 2.203 | 173.199 |
| 4 | `Suomi-NPP_20210501T114800.000Z` | Suomi-NPP | `VNP14IMG` + `VNP03IMG` | DAY | 1.503 | 174.611 |
| 5 | `NOAA-20_20210501T231800.000Z` | NOAA-20 | `VJ114IMG` + `VJ103IMG` | NIGHT | 1.115 | 167.565 |

- **Toplam beklenen transfer:** **867.87 MiB** (`< 1024 MiB` sert bütçe sınırı).
- **Sert bütçe sınırları:** `max_granule_pairs <= 5`, `max_transfer_bytes <= 1 GiB` (yeniden denemeler, hatalı yanıtlar ve kısmi okumalar dahil), `max_wall_seconds <= 900s`, `max_cpu_threads <= 2`, `max_ram_mib <= 2048`, `max_temp_disk_bytes <= 2 GiB`, `single_worker = True`, `cpu_only = True`.

## 3. Uygulanan Bileşenler

1. **`apps/api/afet360_api/wildfire/cloud_real_pilot.py`**:
   - `RealPilotBudget`, `RealPilotGranulePair`, `RealPilotPlan` (sentetik ID ve platform/ürün uyuşmazlığı reddi).
   - `validate_real_pilot_readiness` (8/8 zorunlu ön-kontrol kapısı).
   - `download_granule_with_accounting` (TLS `verify=True`, yalnızca `TRUSTED_EARTHDATA_AUTH_HOSTS` üzerine Bearer gönderimi, yönlendirmede Authorization temizliği, HDF5 magic kontrolü, başarısız/kısmi/retry baytlarının tamamının `1 GiB` bütçeden düşülmesi).
   - `process_real_viirs_pair` (`h5py` + `ctx.to_32635` + Muğla 229/813 EPSG:32635 + 9 kapsama metriği + `deterministic_revision_id` / `deterministic_provenance_id`).
   - `RealPilotCheckpointStore` (atomik yazım, resume sırasında kümülatif transferin korunması, çelişkili/bozuk checkpoint durumunda fail-closed `RealPilotCheckpointError`, geçici ham HDF5 dosyalarının **yalnızca doğrulanmış çıktı ve checkpoint commit sonrası** silinmesi).
   - `export_real_pilot_bundle` (`real-pilot-...`, `DataOrigin.OBSERVED`, 0 ham HDF5/NetCDF, tam SHA-256 ve gizli bilgi taraması).
   - `import_real_pilot_to_quarantine` (9 doğrulama kontrolü, kopya tespiti, `.local/research/wildfire/` hedefi kalıcı olarak ENGELLİ).
2. **`scripts/wildfire_cloud_acquire.py`**: `run-shard`, `resume-shard`, `export-bundle`, `inspect-import`, `import-bundle` artık hem `SYNTHETIC` (varsayılan) hem `APPROVED_REAL_PILOT` yollarını destekler.
3. **`scripts/build_cloud_pilot_source_bundle.py`**: Yerel gitignored `AFET360_Cloud_Pilot_Source_Bundle.zip` + `.sha256` üreticisi (sıfır sır taramalı, Muğla AOI v1 SHA-256 doğrulamalı).
4. **`notebooks/AFET360_Wildfire_Cloud_Acquisition_Colab.ipynb`**: 16 hücreli, sıfır kodlamalı, çıktıları temizlenmiş (`0`), `Run All` güvenli (`ENABLE_REAL_CLOUD_PILOT = False`, `ENABLE_REAL_CLOUD_ACQUISITION = False`) Google Colab akışı.
5. **`tests/wildfire/test_wf_4a_cloud_real_pilot.py`**: 17 senaryo / 16 test fonksiyonu (tüm güvenlik, bütçe, yeniden deneme, resume, bozuk checkpoint, bundle, karantina, CLI ve notebook denetimlerini kapsar; CI'da `scripts/quality.py` içine dahil edildi).

## 4. Bilimsel ve Doğrulama Sınırları

- Yerel ve CI testleri 100% çevrimdışı mock/sentetik HDF5 fixture'lar üzerinde yürütülmüştür (`0 B` gerçek bilimsel toplu veri aktarımı; yalnızca `< 100 KiB` resmî NASA CMR metadata sorgusu yapılmıştır).
- **Canlı Google Colab çalıştırması:** `NOT_RUN` (`READY_FOR_USER_EXECUTION`). Kullanıcı gerçek pilotu Google Colab üzerinde kendisi çalıştıracaktır.
- **Gerçek Phase 4B:** `NOT_STARTED`. Gerçek model eğitimi, negatif etiket üretimi ve araştırma tahmini **0**'dır.
- **Frontend (`apps/web/`):** **0** değişiklik.
