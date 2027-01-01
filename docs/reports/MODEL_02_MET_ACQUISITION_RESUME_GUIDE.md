# AFET360 — MODEL-02 Ulusal Günlük ERA5 Sürekli Edinim ve Güvenli Devam (Resume) Kılavuzu

- **Tarih:** 1 Ocak 2027
- **Kaynak Veri Seti:** Copernicus CDS `derived-era5-single-levels-daily-statistics` (`DOI: 10.24381/cds.4991cf48`, `CC-BY-4.0`)
- **Kalıcı Çalışma Dizini:** `C:\Users\Erdem\Documents\AFET360-Meteorology-MET3\.local\research\meteorology\met3`
- **Güncel Arşiv Durumu:** **`PARTIAL / IN_PROGRESS`** (`105/105` gerçek paket doğrulanmadan `COMPLETE` ilan edilmez)
  - Smoke Kapısı: **`3 / 3 VERIFIED_COMPLETE`**
  - Ulusal Paketler: **`4 / 105 VERIFIED_COMPLETE`** (`era5_tr_tmax_1991`, `era5_tr_tmin_1991`, `era5_tr_prcp_1991`, **`era5_tr_tmax_1992`** [`1.530.564 B`, SHA-256 `40be3d14d66ddcadc6ec99b055e4a55d681039d753b0c0a8c9190e97164eb194`, `366/366` artık yıl doğrulandı])
  - Aktif Kuyrukta (`QUEUED`): **`0 / 105`**
  - Gönderilmemiş (`NOT_SUBMITTED`): **`101 / 105`** (sıradaki paket: `era5_tr_tmin_1992`)
  - ERA5 Alt Bütçe Kullanımı: **`5.817.835 B`** (`5,55 MiB`) / `1.073.741.824 B` (`1,00 GiB`, kullanım `%0,54`)

---

## 1. Dayanıklı Edinim Motoru Özellikleri (`scripts/meteorology_era5_acquisition.py`)

- **Tek İşçi Kilidi (Single-Worker Lease):** `era5_worker.lease.json` atomik `os.replace` ile yazılır; aynı çalışma dizininde ikinci bir işçi başlatılması engellenir.
- **Tek Aktif CDS İsteği & Duplicate Engeli:** `MAX_CONCURRENT_CDS_REQUESTS = 1`; hâlihazırda `cds_request_id` veya `VERIFIED_COMPLETE` statüsü olan paketler asla yeniden gönderilmez.
- **Otomatik İndirme & 13-Kapılı Bilimsel QA:** Sunucuda tamamlanan paket otomatik indirilir, SHA-256, grid parmak izi, takvim/artık yıl (`365`/`366`), NaN/Inf ve birim kontrollerinden geçer.
- **Üstel Geri Çekilme (Exponential Backoff):** Varsayılan `30 s` → `1.5×` artış → en fazla `300 s` bekleme ile sağlayıcı kuyruk/rate-limit kurallarına uyar.
- **Sert 1 GiB Alt Bütçe Koruması:** `era5_core >= 1.073.741.824 B` olduğunda döngü otomatik durur.

---

## 2. Windows PowerShell Operasyon Komutları

### A. Durum Sorgulama (Salt Okunur, `0 B`)
```powershell
$env:PYTHONPATH = "C:\Users\Erdem\Documents\AFET360-Model-02\apps\api"
& "C:\Users\Erdem\Documents\AFET360\.venv\Scripts\python.exe" `
  "C:\Users\Erdem\Documents\AFET360-Model-02\scripts\meteorology_era5_acquisition.py" `
  --work-dir "C:\Users\Erdem\Documents\AFET360-Meteorology-MET3\.local\research\meteorology\met3" `
  status
```

### B. Sürekli Arşiv Tamamlama Başlatma (Önerilen: Sınırlı Oturum veya Tam Döngü)
```powershell
$env:PYTHONPATH = "C:\Users\Erdem\Documents\AFET360-Model-02\apps\api"
& "C:\Users\Erdem\Documents\AFET360\.venv\Scripts\python.exe" `
  "C:\Users\Erdem\Documents\AFET360-Model-02\scripts\meteorology_era5_acquisition.py" `
  --work-dir "C:\Users\Erdem\Documents\AFET360-Meteorology-MET3\.local\research\meteorology\met3" `
  run-loop --approve-real-acquisition --poll-initial-seconds 30 --poll-max-seconds 300 --max-packages 105
```

### C. Güvenli Durdurma (Mevcut Checkpoint Sonrası Temiz Çıkış)
```powershell
$env:PYTHONPATH = "C:\Users\Erdem\Documents\AFET360-Model-02\apps\api"
& "C:\Users\Erdem\Documents\AFET360\.venv\Scripts\python.exe" `
  "C:\Users\Erdem\Documents\AFET360-Model-02\scripts\meteorology_era5_acquisition.py" `
  --work-dir "C:\Users\Erdem\Documents\AFET360-Meteorology-MET3\.local\research\meteorology\met3" `
  stop
```

### D. Kesinti Sonrası Tekil Resume & Yerel Doğrulama
```powershell
$env:PYTHONPATH = "C:\Users\Erdem\Documents\AFET360-Model-02\apps\api"
& "C:\Users\Erdem\Documents\AFET360\.venv\Scripts\python.exe" `
  "C:\Users\Erdem\Documents\AFET360-Model-02\scripts\meteorology_era5_acquisition.py" `
  --work-dir "C:\Users\Erdem\Documents\AFET360-Meteorology-MET3\.local\research\meteorology\met3" `
  resume --approve-real-acquisition --wait-seconds 60

& "C:\Users\Erdem\Documents\AFET360\.venv\Scripts\python.exe" `
  "C:\Users\Erdem\Documents\AFET360-Model-02\scripts\meteorology_era5_acquisition.py" `
  --work-dir "C:\Users\Erdem\Documents\AFET360-Meteorology-MET3\.local\research\meteorology\met3" `
  verify
```

---

## 3. Bulut / Kaggle Değerlendirmesi

- **Lisans:** Copernicus ERA5 (`CC-BY-4.0`) özel Google Drive / özel Kaggle ortamına aktarıma lisans açısından uygundur.
- **Kaynak Kullanımı:** Kalan `101` paket `~1,5 MiB/paket ≈ 155 MiB` toplam hacme sahiptir; darboğaz yerel CPU/RAM değil ECMWF CDS kuyruk süresidir. Bu nedenle **yerel `run-loop` yeterlidir** ve Kaggle oturumu başlatmak gerekli değildir.
