# AFET360 — MODEL-01R Günlük ERA5 Ulusal Arşiv Tamamlama Raporu

**Tarih:** 30 Aralık 2026  
**Dal / Worktree:** `antigravity/model01-national-shared-data` · `AFET360-Model-01` (PR #73)  
**Kaynak Veri Seti:** Copernicus CDS `derived-era5-single-levels-daily-statistics` (`DOI: 10.24381/cds.4991cf48`, `CC-BY-4.0`)  
**Nihai Arşiv Statüsü:** **`PARTIAL / IN_PROGRESS_PROVIDER_QUEUE`** (`105/105` gerçek doğrulanmış paket olmadan `COMPLETE` ilan edilmez)

---

## 1. Gerçek Tamamlanan Paketler ve CDS Kuyruk Durumu

Önceki oturumda gönderilen `era5_tr_tmax_1991` (`8b078231-32d7-40c8-ab24-217fd84a32e9`) isteği yeniden gönderilmeden `get_remote()` ile kontrol edilmiş, tamamlandığı doğrulandıktan sonra indirilip QA'dan geçirilmiştir. Ardından tek aktif CDS isteği (`MAX_CONCURRENT_CDS_REQUESTS=1`) ve TLS doğrulaması (`verify=True`) korunarak sıradaki paketler ilerletilmiştir:

| Paket ID | Rol / Yıl | Değişken & İstatistik | CDS Request ID | Durum | Boyut (B) | SHA-256 (İlk 16) | 13-Kapılı QA |
| --- | --- | --- | --- | --- | ---: | --- | :---: |
| `smoke_tmax_2024_07` | Smoke (`2024-07`) | `2m_temperature` `daily_maximum` | `d6a6c623-2a0c-4a8e-ae31-6137bb367756` | `VERIFIED_COMPLETE` *(korundu)* | `27.686` | `3beb8b50cbbc808c` | **PASS** |
| `smoke_tmin_2024_07` | Smoke (`2024-07`) | `2m_temperature` `daily_minimum` | `5c1d87e1-7f92-4246-9ead-00fc81c45d33` | `VERIFIED_COMPLETE` *(korundu)* | `27.559` | `4ad40ac031d630b4` | **PASS** |
| `smoke_prcp_2024_07` | Smoke (`2024-07`) | `total_precipitation` `daily_sum` | `8ce6edb5-0f06-4af1-8164-ba44f1913df4` | `VERIFIED_COMPLETE` *(korundu)* | `26.938` | `c3906d1706073d12` | **PASS** |
| **`era5_tr_tmax_1991`** | **Ulusal Ref (`1991`)** | `2m_temperature` `daily_maximum` | **`8b078231-32d7-40c8-ab24-217fd84a32e9`** | **`VERIFIED_COMPLETE`** | **`1.517.688`** | **`aea7c4b160d48bcd`** | **PASS** |
| **`era5_tr_tmin_1991`** | **Ulusal Ref (`1991`)** | `2m_temperature` `daily_minimum` | **`9b960726-2ff1-49ce-8bcc-cf58212989ff`** | **`VERIFIED_COMPLETE`** | **`1.544.259`** | **`80dedc1fae446026`** | **PASS** |
| **`era5_tr_prcp_1991`** | **Ulusal Ref (`1991`)** | `total_precipitation` `daily_sum` | **`27df0cb6-2b05-4001-bacf-3d27020e20d7`** | **`QUEUED`** *(ECMWF kuyruğu)* | `0` | — | `PENDING` |

- **Smoke Kapısı:** **`3 / 3 VERIFIED_COMPLETE`** (`0 B` tekrar indirme).
- **Ulusal Paket Özeti (`105` Toplam = `90` Referans `1991–2020` + `15` Değerlendirme `2021–2025`):**
  - **`VERIFIED_COMPLETE`:** **`2 / 105`** (`era5_tr_tmax_1991`, `era5_tr_tmin_1991`)
  - **Aktif Kuyrukta (`QUEUED`):** **`1 / 105`** (`era5_tr_prcp_1991`, CDS ID `27df0cb6-2b05-4001-bacf-3d27020e20d7`)
  - **Gönderilmemiş (`NOT_SUBMITTED`):** **`102 / 105`**
- **Sonsuz Bloklayıcı Bekleme Yasağı:** `era5_tr_prcp_1991` ECMWF CDS sunucusunda `QUEUED` durumunda olduğundan sonsuz bekleme yapılmamış; gerçek Request ID, kalıcı checkpoint (`era5_acquisition_state.json`) ve kalan `102` paketlik plan eksiksiz korunmuştur.

---

## 2. Gerçek Bilimsel QA Sonuçları (`5 / 5` Yerel Paket PASS)

- **Zaman Koordinatı ve Kronolojik Bütünlük:** `era5_tr_tmax_1991` ve `era5_tr_tmin_1991` için beklenen `365` gün = gerçek `365` gün (`0` eksik gün, `0` mükerrer tarih, UTC ekseni geçerli).
- **Birim & CF Metadata:** Sıcaklıklar `K` (`257,14..319,37 K` Tmax; `241,51..305,60 K` Tmin), yağış smoke `m` (`0,0..0,0167 m`).
- **Grid Fingerprint:** Her iki ulusal 1991 paketi birebir aynı grid parmak izini verir: `b9f14ab66def1da510006eeb5166e00a014ddb7399b60da674b505ed30ad1272` (`0,25° × 0,25°`, Türkiye bbox `[42.25, 25.5, 35.75, 45.0]`).
- **Eksik Veri:** Tüm `5/5` yerel pakette `0` NaN, `0` Inf.
- **`Tmax >= Tmin` Fiziksel Tutarlılık Doğrulaması:**
  - Smoke (`2024-07`): `1.085 / 1.085` grid-gün **`PASS`** (`0` ihlal, `min_dtr=7,1167 K`, `mean_dtr=13,6868 K`).
  - **Ulusal `1991` (`era5_tr_tmax_1991` vs `era5_tr_tmin_1991`):** **`778.545 / 778.545` grid-gün `PASS`** (`0` ihlal, `min_dtr=0,1255 K`, `mean_dtr=8,4775 K`, `max_dtr=25,3545 K`).
- **ECMWF Known-Issue Guard & Provenance İzolasyonu:**
  - Birikimli yağış (`total_precipitation`, `daily_sum`, `m`, `>= 0`) koruması aktif; `derived-era5-single-levels-daily-statistics` veri seti, `DROUGHT-2R` aylık onarılmış ERA5-Land (`era5_land_turkiye_spi_v2_repaired_1989_2025.npz`, SHA-256 `2a6ab492c8c35905c624add143c4f101d414f3c14a6eb6d37829765c9fb99b6b`) arşivinden tamamen izole edilmiştir.
  - Eksik `103` yıllık paket hiçbir sentetik/uydurma yöntemle tamamlanmamıştır.

---

## 3. MET-3 Kalıcı Transfer Defteri Muhasebesi

| Kategori | MODEL-01 Öncesi (B) | MODEL-01R Yeni Transfer (B) | Toplam Kullanım (B) | Bütçe Tavanı (B) | Kalan Bütçe |
| --- | ---: | ---: | ---: | ---: | ---: |
| `ghcn_extended` (`59` ist.) | `75.246.080` | `0` | `75.246.080` | `157.286.400` (`150 MiB`) | `82.040.320 B` (`78,24 MiB`) |
| `era5_core` (`3` smoke + `2` ulusal) | `82.183` | **`3.061.947`** (`2,92 MiB`) | **`3.144.130`** (`3,00 MiB`) | `1.073.741.824` (`1,00 GiB`) | **`1.070.597.694 B` (`1.021,00 MiB`)** |
| **Toplam MET-3 Defteri** | **`75.328.263`** | **`3.061.947`** | **`78.390.210`** (`74,76 MiB`) | **`1.342.177.280`** (`1,25 GiB`) | **`1.263.787.070 B` (`1,177 GiB`)** |

*Gözlenen yıllık ulusal paket boyutu `~1,53 MiB` olduğundan kalan `103` paketin toplamı `~158 MiB` olacak ve `1,00 GiB` `era5_core` alt bütçesinin altında kalacaktır.*

---

## 4. Kesintisiz Devam (Resume) Komutu

```powershell
$env:PYTHONPATH = "C:\Users\Erdem\Documents\AFET360-Model-01\apps\api"
& "C:\Users\Erdem\Documents\AFET360\.venv\Scripts\python.exe" `
  "C:\Users\Erdem\Documents\AFET360-Model-01\scripts\meteorology_era5_acquisition.py" `
  --work-dir "C:\Users\Erdem\Documents\AFET360-Meteorology-MET3\.local\research\meteorology\met3" `
  resume --approve-real-acquisition --wait-seconds 60
```
