# AFET360 — WF-4A Yerel Kurtarma Kapanış Raporu (`WF_4A_LOCAL_RECOVERY_CLOSURE_REPORT`)

- **Tarih:** 9 Aralık 2026
- **Aktif Ajan:** Google Antigravity
- **Çalışma Dalı / PR:** `antigravity/phase-4a-wildfire-historical-data` · Draft PR #6
- **Başlangıç Doğrulanan HEAD:** `207d5a081f73f28d5aaa01db34adeb21710abd63`
- **Yerel Kurtarma Kararı:** **`WF-4A-PARALLEL-PRODUCTION-RECOVERY: ACCEPTED / CLOSED — PRIMARY_PERIOD_COMPLETED`**
- **Global WF-4A Durumu:** **`IN_PROGRESS — WAITING_FOR_VIIRS`** *(Google Colab VIIRS `pkg-04..pkg-31` tamamlanıp yerel arşivle uzlaştırılana kadar kapalı ilan edilmez)*

---

## 1. CI Kurtarma Analizi (GitHub Actions Run `48350723202`)

`207d5a081f73f28d5aaa01db34adeb21710abd63` üzerinde koşan GitHub Actions run **`48350723202`** (`Run backend, frontend, integration, recovery and security gates`) **`17/19 PASS, 2 FAIL`** ile sonlanmıştır.

### 1.1 Gerçek Başarısızlık Nedenleri

| Kapı | Run `48350723202` Durumu | Gerçek Kök Neden | Uygulanan / Önerilen Çözüm |
| --- | --- | --- | --- |
| `ruff-format` | **`FAIL`** (`exit=1`) | `scripts/quality_security.py` içinde (commit `a6d996c` kaynaklı) 2 satır biçimlendirme sapması (`lines 185–188` ve `284–288`). | **Çözüldü:** `ruff format scripts/quality_security.py` uygulandı; 5/5 kalite kapısı dosyası `ruff format --check` PASS. |
| `pnpm-audit` | **`FAIL`** (`exit=1`) | Lockfile dondurma sonrası yayımlanan 4 upstream `devDependencies` güvenlik bildirimi (`apps/web` `eslint` / `eslint-config-next` geçişli bağımlılıkları): `cross-spawn@7.0.6` (**1 critical** `1250823`, **2 high** `1251546`, `1251581`; yama `>=7.1.1`) ve `minimatch@11.0.9` (**1 low** `1251593`; yama `>=11.0.10`). | **Kullanıcı Onayı Bekleniyor (Değiştirilmedi):** Güvenlik kontrolü bypass edilmedi ve ortak dependency dosyalarına dokunulmadı. Aşağıdaki Bölüm 1.2'deki minimum çözüm planı onayınıza sunulur. |
| Diğer 17 Kapı (`ruff-lint`, `mypy`, `pytest`, `science-generated`, `uv-lock`, `frontend-lint`, `frontend-typecheck`, `science-ts`, `vitest`, `isolated-operations`, `migration-drift`, `backup-restore`, `frontend-build`, `playwright`, `gitleaks`, `uv-audit`, `actionlint`) | **`PASS`** (`17/17`) | Tümü eksiksiz geçti. | Değişiklik gerekmedi. |

### 1.2 `pnpm-audit` İçin Minimum Çözüm Planı (Kullanıcı Onayı Gerekli)

- **Kapsam:** Yalnızca kök `package.json` (`pnpm.overrides` bloğu) ve `pnpm-lock.yaml`.
- **Değişiklik:**
  ```json
  "pnpm": {
    "overrides": {
      "cross-spawn": ">=7.1.1",
      "minimatch": ">=11.0.10"
    }
  }
  ```
  ardından `pnpm install --lockfile-only` (veya hedefli lockfile güncellemesi) + `pnpm audit --json` doğrulaması.
- **Etki:** `apps/web/` kaynak koduna, çalışma zamanı (`dependencies`) paketlerine veya UI tasarımına **sıfır değişiklik**; yalnızca `devDependencies` (`eslint` zinciri) içindeki 2 geçişli paketi yama sürümlerine yükseltir. Güvenlik kapısı kesinlikle bypass edilmez.
- **Politika:** Frozen frontend / ortak dependency dosyası kuralı gereği bu değişiklik kullanıcı açık onayı olmadan uygulanmamıştır.

---

## 2. Yerel Bilimsel Arşiv Kapanış Kanıtları (Doğrudan Disk ve SHA-256 Denetimi)

| Kaynak | Kapsam | Dosya / Kayıt | SHA-256 / Bütünlük | Eksik / Bozuk / Mükerrer | Kaynak Revizyon & Haklar | Geçici Kalıntı |
| --- | --- | --- | --- | --- | --- | --- |
| **FIRMS VIIRS Standard** | `2018–2025` | `1.360/1.360` pencere (`14.691` bbox / `10.412` AOI) | 4 işlenmiş dosya SHA-256 doğrulandı | `0` eksik / `0` bozuk / `0` mükerrer | NASA Open Data (EOSDIS/FIRMS) | `0 B` |
| **Copernicus EFFIS** | `2018–2025` Muğla | `156/156` yanmış alan poligonu | SHA-256 doğrulandı | `0` eksik / `0` bozuk | CC BY 4.0 (Copernicus EMS) | `0 B` |
| **Open-Meteo ERA5 (`pkg-01a`)** | `2018–2025` | `40/40` batch (`3.296.016` satır, `8` yıllık shard) | 8/8 yıllık `.jsonl.gz` SHA-256 doğrulandı | `0` eksik / `0` bozuk / `0` eksik değer | CC BY 4.0 (Open-Meteo / C3S) | `0 B` |
| **CDS ERA5-Land (`pkg-01b`)** | Birincil `2021–2025` (`60/60`) + `2020-10..12` (`3/3`) + `10` tarihsel | **`73/96` ay** (`365/365` `.nc` dosyası) | `365/365` dosya mevcut ve geçerli HDF5/NetCDF başlık doğrulamalı | `0` eksik birincil / `0` bozuk / `0` `.tmp` (`23` tarihsel ay isteğe bağlı) | Copernicus C3S Licence | `0 B` |
| **NOAA GFS 0.25° (`pkg-02`, G1)** | `2021–2025` May–Eki + Şub 15–28 | **`990/990` gün** (`19.800` GRIB2 mesajı) | **`990/990` SHA-256 birebir EŞLEŞTİ** (`bad=0`) | `0` eksik / `0` bozuk / `strict_as_of=0` | NOAA Public Domain | `0 B` |
| **NASA VNP13A1 v002 (`pkg-03`)** | `2020-12-18..2025-12-27` (`h20v05`) | **`232` benzersiz kompozit** (`20` HDF5 + `212` AppEEARS) | **`232/232` SHA-256 birebir EŞLEŞTİ** (`bad=0`), `4` granülde `0,0` parity farkı | `0` eksik (`230/230` 2021–2025 + `2` sınır-ötesi), `0` bozuk | NASA LP DAAC Open Data | `0 B` |
| **ESA WorldCover 2021 `v200`** | Statik 2021 (`N36E027`) | `1.042/1.042` hücre (`229` + `813`) + kara/deniz maskesi | 3/3 dosya SHA-256 doğrulandı | `0` eksik / `0` bozuk | CC BY 4.0 (ESA WorldCover) | `0 B` |
| **Copernicus DEM GLO-30** | Statik 2011–2015 DSM (`EPSG:32635`) | `6` ham pafta + `4` COG + `1.042/1.042` hücre | 4/4 COG SHA-256 doğrulandı | `0` eksik / `0` bozuk | Copernicus DEM Licence | `0 B` |
| **Yerel VIIRS Pilotu** | `2021-07-15..18` | `14` ardışık pilot çifti korundu | Pilot özetleri doğrulandı | Global `pkg-04..31` Colab'da `IN_PROGRESS` | NASA EOSDIS / LAADS DAAC | `0 B` |

- **Toplam Kalıcı Wildfire Arşivi (`.local/research/wildfire/`):** `989,60 MiB` (`4.122` dosya, staging öncesi); staging eklendikten sonra `~990,55 MiB`.
- **Toplam Terrain Arşivi (`.local/terrain/`):** `351,22 MiB` (`91` dosya).
- **Geçici Disk (`streaming_temp`, `streaming_temp_ndvi`, `*.tmp`):** **`0 B`**.
- **Aktif Yerel Downloader Süreci:** **`0`** (`Get-Process` ile doğrulandı).
- **Kanonik Bilimsel Parity ve Test Baseline:** `27/27` `tests/wildfire/test_phase4a_wildfire.py` baseline + `3/3` yeni `test_wf4b_pre_assembly.py` testi korundu.
- **Worktree İzolasyonu:** `AFET360-Earthquake`, `AFET360-WildfireML`, `AFET360-CloudAcquisition` worktree'leri ve PR #7/#8/#9 değiştirilmeden korundu.

---

## 3. Bilimsel Sınırlar ve Kapanış Hükmü

1. **WF-4A-PARALLEL-PRODUCTION-RECOVERY:** **`ACCEPTED / CLOSED — PRIMARY_PERIOD_COMPLETED`** *(yerel 2021–2025 birincil dönem + 2020-Q4 warm-up edinimi, SHA-256 bütünlüğü ve temizlik koşulları eksiksiz doğrulandı).*
2. **Global WF-4A:** **`IN_PROGRESS — WAITING_FOR_VIIRS`** *(Google Colab VIIRS `pkg-04..31` üretimi tamamlanmadan ve yerel arşivle uzlaştırılmadan kapatılmaz; global VIIRS tamamlanma sayısı uydurulmaz).*
3. **Gerçek ML Dataset & Eğitim:** **`NOT_STARTED`** (`negative_label_count = 0`, `strict_as_of_eligible = 0`).
