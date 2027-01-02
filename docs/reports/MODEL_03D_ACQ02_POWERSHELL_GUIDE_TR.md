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
- Kalıcı `403` kanıtlanan bir paket (`glofas_v5_tr_dis24_2005`, eski `558df7d5-e612-4ec3-b55e-18933d248d7b` ve onaylı yeni `c5c7defa-1197-41f7-bb74-b7bc22c23d4b`) ECMWF CADS sunucu taraflı önbellek eşleşmesi nedeniyle aynı bozuk Ceph nesnesine yönlenmektedir; otomatik yeni istek gönderilmez (`MODEL_03D_ACQ02R2_REQUEST_RECOVERY_REPORT.md`).
- **Not:** `2005` için Seçenek A (yarı-yıllık `H1/H2` bölme) veya Seçenek B (`--skip-blocked` ile `2006–2025` devamı) kullanıcı onayı sonrası etkinleştirilmeden önce `resume` komutu `2005` paketinde fail-closed (`EXIT_CODE=2`) duracaktır. Onay sonrası standart `resume` komutu aynı kalır:
```powershell
Set-Location C:\Users\Erdem\Documents\AFET360-Model-02
uv run --with httpx --with xarray --with h5netcdf --with h5py python scripts/flood_glofas_ewds_acquisition.py resume --max-packets 46 --max-wait-seconds 7200 --min-poll-seconds 30 --max-poll-seconds 300
```
