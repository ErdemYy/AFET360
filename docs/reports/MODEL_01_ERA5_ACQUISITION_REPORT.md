# AFET360 — MODEL-01A Ulusal Günlük ERA5 Edinim Raporu

**Tarih:** 29 Aralık 2026  
**Dal / Worktree:** `antigravity/model01-national-shared-data` · `AFET360-Model-01`  
**Kaynak Veri Seti:** Copernicus CDS `derived-era5-single-levels-daily-statistics` (`DOI: 10.24381/cds.4991cf48`, `CC-BY-4.0`)  
**Edinim Durumu:** **`PARTIAL / IN_PROGRESS_PROVIDER_QUEUE`** (`105/105` tamamlanmadan `COMPLETE` ilan edilmez)

---

## 1. Gerçek Güncel Disk, Smoke Kapısı ve Ulusal Paket Durumu

- **Smoke Kapısı (`3 / 3 VERIFIED_COMPLETE` — Yeniden İndirme `0 B`):**
  1. `smoke_tmax_2024_07.nc` (`27.686 B`, CDS ID `d6a6c623-2a0c-4a8e-ae31-6137bb367756`, SHA-256 `3beb8b50cbbc808c...`) — `VERIFIED_COMPLETE`
  2. `smoke_tmin_2024_07.nc` (`27.559 B`, CDS ID `5c1d87e1-7f92-4246-9ead-00fc81c45d33`, SHA-256 `4ad40ac031d630b4...`) — `VERIFIED_COMPLETE`
  3. `smoke_prcp_2024_07.nc` (`26.938 B`, CDS ID `8ce6edb5-0f06-4af1-8164-ba44f1913df4`, SHA-256 `c3906d1706073d12...`) — `VERIFIED_COMPLETE`
- **Ulusal 35 Yıllık Plan (`105` Mantıksal / Fiziksel Yıllık Paket: `90` Referans `1991–2020` + `15` Değerlendirme `2021–2025`):**
  - **Tamamlanan Ulusal Paket Sayısı:** **`0 / 105`**
  - **ECMWF CDS Sunucusunda Aktif Çalışan (`RUNNING`):** **`1 / 105`**
    - Paket: `era5_tr_tmax_1991` (`2m_temperature`, `daily_maximum`, `1991`, `365` gün, bbox `[42.25, 25.5, 35.75, 45.0]`)
    - CDS Request ID: **`8b078231-32d7-40c8-ab24-217fd84a32e9`**
    - Yaşam Döngüsü Gözlemi: `NOT_SUBMITTED` → `QUEUED` (ilk 50 sn) → **`RUNNING`** (ECMWF CDS sunucusunda `8.760` saatlik adımdan yıllık günlük maksimum hesaplanıyor; `90 sn` ve `120 sn` sınırlı yoklamalarda aktif `RUNNING` doğrulandı).
  - **Gönderilmemiş (`NOT_SUBMITTED`):** **`104 / 105`**
- **ECMWF Servis Koruma ve Güvenlik Kuralları:**
  - `MAX_CONCURRENT_CDS_REQUESTS = 1` korundu (aktif `RUNNING` istek varken 2. istek gönderilmedi; `0` mükerrer istek).
  - TLS doğrulaması daima açık (`verify=True`).
  - Sonsuz bekleme döngüsü yapılmadı; kalıcı checkpoint (`era5_acquisition_state.json`) ve kalıcı transfer defteri (`era5_transfer_ledger.json`) korundu.

---

## 2. Kalıcı Transfer Defteri ve Gerçek Kalan Bütçe Muhasebesi

Onaylı toplam MET-3 bütçesi **`1,25 GiB` (`1.342.177.280 B`)** (bunun **`1,00 GiB` / `1.073.741.824 B`** bölümü `era5_core` alt sınırıdır):

| Kategori | Önceki Kullanım (B) | MODEL-01 Yeni İndirme (B) | Toplam Kullanım (B) | Alt Sınır / Toplam Tavan (B) | Gerçek Kalan Bütçe |
| --- | ---: | ---: | ---: | ---: | ---: |
| `ghcn_extended` (`59` ist.) | `75.246.080` | `0` | `75.246.080` | `157.286.400` (`150 MiB`) | `82.040.320 B` (`78,24 MiB`) |
| `era5_core` (`3/3` smoke) | `82.183` | `0` *(1 paket `RUNNING`)* | `82.183` | `1.073.741.824` (`1,00 GiB`) | **`1.073.659.641 B` (`1.023,92 MiB`)** |
| `metadata_probes` | `0` | `0` | `0` | — | — |
| **Toplam MET-3 Defteri** | **`75.328.263`** | **`0`** | **`75.328.263`** (`71,84 MiB`) | **`1.342.177.280`** (`1,25 GiB`) | **`1.266.849.017 B` (`1,180 GiB`)** |

---

## 3. Kesintisiz Devam (Resume) Komutu ve Colab/Kaggle Planı

Aktif `8b078231-32d7-40c8-ab24-217fd84a32e9` (`era5_tr_tmax_1991`) isteği `AVAILABLE` durumuna geçtiğinde aşağıdaki komutla sıfır mükerrer istekle indirilir ve doğrulanır:

```powershell
$env:PYTHONPATH = "C:\Users\Erdem\Documents\AFET360-Model-01\apps\api"
& "C:\Users\Erdem\Documents\AFET360\.venv\Scripts\python.exe" `
  "C:\Users\Erdem\Documents\AFET360-Model-01\scripts\meteorology_era5_acquisition.py" `
  --work-dir "C:\Users\Erdem\Documents\AFET360-Meteorology-MET3\.local\research\meteorology\met3" `
  resume --approve-real-acquisition --wait-seconds 60
```

Uzun süreli `105` paketlik seri çekim için mevcut bağımsız Colab notebook'u (`notebooks/AFET360_Meteorology_ERA5_Acquisition_Colab.ipynb`, ayrı `MyDrive/AFET360_Meteorology_Outputs/` alanı, Wildfire hattından tam izole) önerilir.
