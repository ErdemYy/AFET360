# AFET360 — MODEL-02R-MET: Ulusal Meteoroloji Veri Tamamlama, Hazırlık Denetimi ve Ayrıştırılmış İstasyon Pilot Araştırma Raporu

- **Tarih:** 1 Ocak 2027
- **Dal / PR:** `antigravity/model02-multihazard-kaggle-training` (PR #74 · mevcut `AFET360-Model-02` worktree'si)
- **Ulusal `MET-P1` Kapısı:** **`BLOCKED / NOT_READY`** (`3 / 105` doğrulanmış günlük ERA5 paketi; `105 / 105` tamamlanmadan ulusal `MET-P1` eğitimi başlatılmaz ve `COMPLETE` ilan edilmez)
- **Ayrıştırılmış İstasyon Pilotu Run ID:** `met-station-pilot-20270101T120906Z-e733eb82` *(ulusal `MET-P1`'den açıkça ayrıştırılmış `6` uzun kayıtlı GHCN-Daily istasyonu araştırma çalışması)*
- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** · `NOT_CALIBRATED` · `forecast_active=false` · `official_warning=false` · `lightgbm_blocked=true` · `reanalysis_is_operational_nwp=false`

---

## 1. Önceki Altı Afet Çalışmasının Korunması

`DR-P1` (`dr-p1-20261230T113914Z-a872cc2f`), `WF-P1` (`wf-p1-20261230T131038Z-33e26050`), `EQ-P1/P2` (`eq-p1-p2-20261230T140924Z-7172faa3`), `LS-P1` (`ls-p1-20261230T143047Z-b8db2e14`), `TS-P1/P2` (`ts-p1-p2-20261230T144814Z-9ab282d7`) ve `AV-P1` (`av-p1-20261230T151535Z-c47a86ca`) çıktıları, veri paketleri ve modelleri değiştirilmeden korunmuştur.

---

## 2. Gerçek ERA5 Arşiv Tamamlama ve 105-Paket Durum Matrisi

Mevcut kalıcı MET-3 checkpoint'i (`era5_acquisition_state.json` & `era5_transfer_ledger.json`) üzerinde:

1. Önceki aktif CDS isteği **`era5_tr_prcp_1991`** (`27df0cb6-2b05-4001-bacf-3d27020e20d7`) yeniden gönderilmeden `resume` ile sorgulandı, tamamlandığı görüldü, indirildi (`1.143.141 B`) ve 13-kapılı bilimsel QA ile **`VERIFIED_COMPLETE`** doğrulandı (**1991 yılı 3/3 değişkenle tam**).
2. Tek aktif istek politikası (`MAX_CONCURRENT_CDS_REQUESTS = 1`) ve sınırlı bekleme (`45 s`) ile sıradaki paket **`era5_tr_tmax_1992`** gönderildi ve ECMWF kuyruğunda **`QUEUED`** (`a0481472-0bab-40ed-890d-50aa2a7edd5e`) olarak kaydedildi. Sınırsız bloklayıcı bekleme yapılmadı.

### 105 Ulusal Paket + 3 Smoke Paket Durum Matrisi

| Paket Grubu / ID | Yıl / Rol | Değişken | CDS Request ID | Durum | Boyut (B) | Bağımsız SHA-256 | Bilimsel QA |
| --- | --- | --- | --- | --- | ---: | --- | :---: |
| `smoke_tmax_2024_07` | Smoke `2024-07` | `t2m` max (`K`) | `d6a6c623-2a0c-4a8e-ae31-6137bb367756` | `VERIFIED_COMPLETE` | 27.686 | `3beb8b50cbbc808c9d0d4ebf68951eca0c76c0e36cd0687ab81fbb4b428f89eb` | **PASS** |
| `smoke_tmin_2024_07` | Smoke `2024-07` | `t2m` min (`K`) | `5c1d87e1-7f92-4246-9ead-00fc81c45d33` | `VERIFIED_COMPLETE` | 27.559 | `4ad40ac031d630b4e83e48e6fd1a0cab3098cade7489644f3dd1756ab566daea` | **PASS** |
| `smoke_prcp_2024_07` | Smoke `2024-07` | `tp` sum (`m`) | `8ce6edb5-0f06-4af1-8164-ba44f1913df4` | `VERIFIED_COMPLETE` | 26.938 | `c3906d1706073d12cc5393c7702cf73b600311041edabfc1ebd87233629aaa84` | **PASS** |
| `era5_tr_tmax_1991` | Ulusal `1991` | `t2m` max (`K`) | `8b078231-32d7-40c8-ab24-217fd84a32e9` | **`VERIFIED_COMPLETE`** | 1.517.688 | `aea7c4b160d48bcdbd22f633390bb418fe4ff54bbcf3665ac10c9a6c3a53db54` | **PASS** |
| `era5_tr_tmin_1991` | Ulusal `1991` | `t2m` min (`K`) | `9b960726-2ff1-49ce-8bcc-cf58212989ff` | **`VERIFIED_COMPLETE`** | 1.544.259 | `80dedc1fae446026ec8394cd2251a6dd35eebf999a49ce25e6093b9ec4c30fee` | **PASS** |
| **`era5_tr_prcp_1991`** | **Ulusal `1991`** | `tp` sum (`m`) | **`27df0cb6-2b05-4001-bacf-3d27020e20d7`** | **`VERIFIED_COMPLETE`** | **1.143.141** | **`f66d21cfb0fa1da9dba33a81d6447d202fd10e81405e41d0ff07e641d685bf72`** | **PASS** |
| **`era5_tr_tmax_1992`** | **Ulusal `1992`** | `t2m` max (`K`) | **`a0481472-0bab-40ed-890d-50aa2a7edd5e`** | **`QUEUED`** | 0 | — | `PENDING` |
| Kalan `101` paket | `1992–2025` | `tmax/tmin/prcp` | — | **`NOT_SUBMITTED`** | 0 | — | `PENDING` |

- **ERA5 Alt Bütçe Muhasebesi:** `4.287.271 B` (`4,09 MiB`) / `1.073.741.824 B` (`1,00 GiB`) — kullanım **`%0,40`**, kalan **`1.069.454.553 B`** (`1.019,91 MiB`).
- **6/6 Yerel NetCDF Bilimsel QA:** `0` NaN/Inf, `0` negatif yağış (`era5_tr_prcp_1991` `min=0,0 m`, `max=0,1404 m`), `778.545 / 778.545` 1991 grid-gününde `Tmin <= Tmax` (`0` ihlal), `365/365` tam gün, yerel `0,25°` grid hizalaması (`27 × 79 = 2.133` hücre) doğrulandı.
- **Kesintisiz Devam (Resume) Komutu:**

```powershell
$env:PYTHONPATH = "C:\Users\Erdem\Documents\AFET360-Model-02\apps\api"
& "C:\Users\Erdem\Documents\AFET360\.venv\Scripts\python.exe" `
  "C:\Users\Erdem\Documents\AFET360-Model-02\scripts\meteorology_era5_acquisition.py" `
  --work-dir "C:\Users\Erdem\Documents\AFET360-Meteorology-MET3\.local\research\meteorology\met3" `
  resume --approve-real-acquisition --wait-seconds 60
```

---

## 3. 81 İl Coğrafi Kapsamı, İstasyon QC ve 1991 ERA5–GHCN Karşılaştırması

- **81 İl Kapsam Raporu:**
  - `54 / 81` ilde GHCN-Daily istasyon metadata'sı (`59` yerel CSV), `71 / 81` ilde ISD metadata'sı (`150` kayıt, `14` indirilen pilot), `78 / 81` ilde en az bir istasyon metadata'sı, **`3 / 81` ilde `0` istasyon metadata'sı** bulunmaktadır.
  - Doğal `0,25°` ERA5 gridi (`1.467` Türkiye kesişen hücre, `2.403` il crosswalk bağı) `105/105` tamamlandığında **`81 / 81`** ili kapsayacaktır.
- **59 GHCN İstasyonu Fiziksel QC (`1991–2025`, `398.194` satır):**
  - **`848`** GHCN kalite bayraklı (Q-flag) kayıt karantinaya alındı (bu eleme ham `Tmin > Tmax` anomalilerini de temizlemiş; kalan temiz kümede `0` `Tmin > Tmax` ve `0` negatif yağış kalmıştır).
  - Artık yıl takvimi (`29 Şubat`) **`290`** kayıtla doğrulandı.
  - Birim normalizasyonu: `tenths of °C → °C`, `tenths of mm → mm`; ERA5 `K → °C`, `m → mm`.
- **Gerçek 1991 ERA5 Ulusal Grid vs GHCN İstasyon Karşılaştırması (`23` eşleşen istasyon):**

| Değişken | Eşleşen Gün Çifti | ERA5 − İstasyon Bias | MAE | RMSE | Pearson $r$ |
| --- | ---: | ---: | ---: | ---: | ---: |
| `TMAX` (°C) | 7.119 | `-1,7648` | `2,1699` | `2,9715` | **`0,9715`** |
| `TMIN` (°C) | 6.853 | `-0,0870` | `1,7954` | `2,4218` | **`0,9598`** |
| `PRCP` (mm) | 6.304 | `-0,1853` | `2,6072` | `8,1310` | **`0,3966`** |

*(Sıcaklıklarda yüksek korelasyon ve klasik grid-hücre soğuk bias'ı; günlük yağışta nokta istasyon vs `0,25°` alan ortalaması temsil farkı gözlenmiştir.)*

---

## 4. Meteoroloji Model Hazırlık Matrisi

| Ürün / Kapsam | Durum | Gerekçe & Sınır |
| --- | --- | --- |
| **`MET-P1` Ulusal (81 İl, ERA5 1991–2025)** | **`BLOCKED / NOT_READY`** | `3 / 105` günlük ERA5 paketi tamamlandı; `105 / 105` olmadan kapı kaldırılmaz. |
| **`MET-STATION-PILOT` (6 Uzun Kayıtlı GHCN İstasyonu)** | **`TRAINED_RESEARCH_STATION_PILOT_ONLY`** | `1991–2015` eğitim (`4.114–6.804` gün), `2016–2020` doğrulama, `2021–2025` bağımsız test; ulusal `MET-P1`'den açıkça ayrıdır. |
| **Operasyonel NWP / As-Of Tahmin (`MET-9` GFS/GEFS)** | **`NOT_MODEL_READY`** | Yalnızca `16` GFS / `8` GEFS pilot günü mevcut (`strict_as_of_eligible = 0`); geçmiş reanaliz operasyonel NWP değildir. |

---

## 5. Ayrıştırılmış GHCN İstasyon Pilotu Araştırma Sonuçları (`met-station-pilot-20270101T120906Z-e733eb82`)

Sıcaklık (`TMAX`/`TMIN`) ve yağış (`PRCP`) için ayrı ürün sözleşmeleri kurulmuş; tüm klimatoloji (`1991–2015` DOY ortalaması), özellik ölçekleme ve hiperparametre seçimi yalnızca eğitim/doğrulama (`2016–2020`) dönemlerinde yapılmıştır. Bağımsız `2021–2025` test sonuçları (`6` istasyon ortalaması):

- **Sıcaklık Sözleşmesi (`TMAX`, °C — 6 İstasyon Ortalaması):**
  - `seasonal_climatology` (eğitim-only): `RMSE = 4,3705 °C`
  - `persistence`: `RMSE = 2,7951 °C`
  - `hist_gradient_boosting_safe` (saf NumPy binned GBR, LightGBM engelli): `RMSE = 2,7800 °C`
  - **`ar_seasonal_ridge`** *(val-seçilen)*: **`RMSE = 2,6259 °C`** *(6/6 istasyonda hem Persistence hem Climatology baseline'larını geçti; istasyon `SS_clim = 0,5580..0,6877`, `SS_pers = 0,1026..0,1414`)*
- **Sıcaklık Sözleşmesi (`TMIN`, °C — `ar_seasonal_ridge`):** İstasyon `RMSE = 1,4959..2,4174 °C`, `SS_clim = 0,4829..0,7725`.
- **Yağış Sözleşmesi (`PRCP`, mm & Olay Bazlı `>= 1,0 mm`):**
  - Sürekli yağış miktarı: `seasonal_climatology` `RMSE = 5,7472 mm` → `ar_seasonal_ridge` **`RMSE = 5,3098 mm`**
  - Islak gün (`>= 1,0 mm`) olayı (val-seçilen eşik): **`CSI = 0,3530`**, **`Brier Skill Score vs Climatology = +0,1567`** (`0,1234..0,2350`).

### Kaynak Kullanımı & Artifact SHA-256 Doğrulaması
- **Yerel CPU (`<= 2` thread):** Duvar süresi **`15,219 s`**, gerçek OS Peak RSS **`162,547 MiB`** (`<= 2.048 MiB`).
- **Pickle-Free Round-Trip Paritesi:** `allow_pickle=false` NPZ yeniden yükleme sapması **`0.0`** (`<= 1e-6` PASS).
- `met_station_pilot_models.npz` (`94.387 B`): `5c897e0a3b5b88d0e535ca60f631b224c6330ae0eb70e5f73881e2001d7094c0`
- `met_station_pilot_study_results.json` (`52.301 B`): `101f110d6e541260ca0bde8fdcae85cc7e40c05b284c071141f25cb97ab52b9e`
- `artifact_manifest.json` (`1.394 B`): `3b9018fb90102640546bde9b23fcd854b6693568447335d4690782df539bc318`
- `MODEL_CARD.md` (`653 B`): `47e34734148f9af280657332f8316609f5991056a75ed3c71557b9e892176f43`

---

## 6. Çapraz Afet Ortak Meteoroloji Katmanı ve Korunan Sınırlar

- **Kuraklık (`DR`):** Aylık ERA5-Land `tp`/`t2m` (PET) ve tamamlandığında günlük ERA5 `prcp` çapraz kontrolü.
- **Orman Yangını (`WF`):** Günlük `Tmax`/`Tmin` ve kurak dönem yağış açığı *(operasyonel NWP değildir)*.
- **Heyelan (`LS`):** Öncül `3/7/30` günlük yağış birikimi ve şiddet–süre eşik araştırması.
- **Çığ (`AV`):** Donma–çözülme sıcaklık döngüsü ve kış yağış yükü araştırması *(günlük kar paketi stratigrafisi yerine geçmez)*.
- **Sel (`FL`):** Aşırı yağış indeksleri (`Rx1day`, `Rx5day`) — doğrulanmış sel etiketleri, DSİ hidrometri ve DTM olmadan sel modeli **`BLOCKED`** kalır.
- **Korunan Sınırlar:** Önceki 6 afet korundu · `apps/web=0` · migration `0` · `main` merge yok · yeni ham VIIRS/DEM/GFS `0 B` · `lightgbm_blocked=true` · `forecast_active=false` · `official_warning=false` · `NOT_CALIBRATED`.
