# AFET360 — MODEL-03D-ACQ-02: Windows PowerShell 5.1 Sürekli Edinim ve Doğrulama Kılavuzu

- **Tarih:** 1 Ocak 2027
- **Çalışma Dizini:** `C:\Users\Erdem\Documents\AFET360-Model-02`
- **ERA5 İzolasyonu:** Bu komutlar yalnızca `C:\Users\Erdem\.ewdsapirc` ve `.local\research\flood\glofas_v5\` dizinini kullanır. Mevcut `.cdsapirc` dosyasına ve aktif ERA5 `run-loop` (PID `34732` dahil) sürecine **hiçbir şekilde dokunmaz**.
- **Aktif Kuyruk Devri:** `glofas_v5_tr_dis24_1980` isteği (`ca2c674c-1bab-4d03-9ca0-75cc2c41f90d`) zaten `RUNNING` olarak checkpoint'tedir. `resume` veya `run-loop` komutu önce bu mevcut isteği (tekrar göndermeden!) tamamlayıp doğrular, ardından `1981–2025` paketlerine sırayla geçer (`30–300 s` geri çekilme, tek aktif istek, `1,20 GiB` katı bütçe sınırı).

---

## 5 Doğrulanmış Windows PowerShell 5.1 Komutu

### 1. Ulusal Sürekli İndirmeyi Başlatma (`run-loop`)
```powershell
Set-Location C:\Users\Erdem\Documents\AFET360-Model-02
uv run --with httpx --with xarray --with h5netcdf --with h5py python scripts/flood_glofas_ewds_acquisition.py run-loop --max-packets 46 --max-wait-seconds 7200 --min-poll-seconds 30 --max-poll-seconds 300
```

### 2. Anlık Durum Sorgulama (`status`)
```powershell
Set-Location C:\Users\Erdem\Documents\AFET360-Model-02
uv run --with httpx --with xarray --with h5netcdf --with h5py python scripts/flood_glofas_ewds_acquisition.py status
```

### 3. Güvenli Durdurma (`stop`)
```powershell
Set-Location C:\Users\Erdem\Documents\AFET360-Model-02
uv run --with httpx --with xarray --with h5netcdf --with h5py python scripts/flood_glofas_ewds_acquisition.py stop
```

### 4. Kaldığı Yerden Devam (`resume`)
```powershell
Set-Location C:\Users\Erdem\Documents\AFET360-Model-02
uv run --with httpx --with xarray --with h5netcdf --with h5py python scripts/flood_glofas_ewds_acquisition.py resume --max-packets 46 --max-wait-seconds 7200 --min-poll-seconds 30 --max-poll-seconds 300
```

### 5. Tamamlanan Arşivi Bağımsız Doğrulama (`verify`)
```powershell
Set-Location C:\Users\Erdem\Documents\AFET360-Model-02
uv run --with httpx --with xarray --with h5netcdf --with h5py python scripts/flood_glofas_ewds_acquisition.py verify
```
*(Yalnızca `46/46` yıllık paket = `16.802` gün, sıfır SHA-256 hatası ve sıfır QA hatası sağlandığında `archive_status: "COMPLETE"` döndürür.)*

---

## 6. HTTP 403 / 429 / 5xx Asset Kurtarma Davranışı (`MODEL-03D-ACQ-02R`)

- `resume` ve `run-loop`, mevcut `request_id` üzerinden `/results` bağlantısını yenileyerek geçici `403`, `429` (`Retry-After`) ve `5xx` hatalarında en fazla `3` sınırlı deneme yapar; üçüncü taraf nesne depolama sunucusuna asla `PRIVATE-TOKEN` göndermez.
- Kalıcı `HTTP 403` (`PERSISTENT_ASSET_403`) veya süresi dolmuş asset (`404`/`410`, `ASSET_EXPIRED_OR_MISSING`) durumunda süreç sonsuz döngüye girmeden `[EWDS RECOVERY HALT]` çıktısı ve çıkış kodu `2` ile **fail-closed** durur; tamamlanmış `VERIFIED_COMPLETE` paketleri (`1980–2004`, `25/46`) ve kümülatif bütçe sayacını korur.
- **Güncel Durum (`MODEL-03D-ACQ-02R3` Sonrası):** `glofas_v5_tr_dis24_2005` paketi yarıyıllık `H1` (`181` gün) + `H2` (`184` gün) ile kurtarılıp kanonik `365` günlük arşivde doğrulandı (**`26 / 46 VERIFIED_COMPLETE`**, `1980–2005` kesintisiz tamamlandı; `662,1981 MiB` / `1,20 GiB`, kalan `566,6019 MiB`).
- **`2006–2025` (`20` Kalan Yıl) İçin Doğrulanmış PowerShell 5.1 Devam Komutu:**
```powershell
Set-Location C:\Users\Erdem\Documents\AFET360-Model-02
uv run --with httpx --with xarray --with h5netcdf --with h5py python scripts/flood_glofas_ewds_acquisition.py resume --max-packets 20 --max-wait-seconds 7200 --min-poll-seconds 30 --max-poll-seconds 300
```
