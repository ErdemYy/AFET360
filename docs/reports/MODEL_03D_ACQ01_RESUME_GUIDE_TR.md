# AFET360 — MODEL-03D-ACQ-01: EWDS GloFAS v5 PowerShell Çalıştırma ve Devam (Resume) Kılavuzu

- **Tarih:** 1 Ocak 2027
- **İzolasyon:** Bu araç yalnızca `C:\Users\Erdem\.ewdsapirc` ve `.local\research\flood\glofas_v5\` dizinini kullanır; aktif ERA5 `run-loop` ve `.cdsapirc` dosyasına **hiçbir şekilde dokunmaz**.
- **Önemli Not:** Tam `46` yıllık (`1980–2025`) ulusal arşiv `~1.097,37 MiB` (`~1,07 GiB`) gerektirir. Mevcut `300 MiB` bütçe tavanı kod içinde katı olarak korunmaktadır (`EWDS_TOTAL_CAP_BYTES = 314.572.800 B`); `300 MiB`'yi aşacak çekim için bütçe tavanı güncellemesi kullanıcı onayıyla yapılmalıdır.

---

## Windows PowerShell Komutları

### 1. 0 B Yetki ve Katalog Kontrolü
```powershell
uv run --with httpx --with xarray --with h5netcdf --with h5py python scripts/flood_glofas_ewds_acquisition.py auth-check
```

### 2. Anlık Durum, Aktif Request ID ve Transfer Bütçesi
```powershell
uv run --with httpx --with xarray --with h5netcdf --with h5py python scripts/flood_glofas_ewds_acquisition.py status
```

### 3. Pilot Smoke Doğrulama (`smoke_2024_07` — Zaten `VERIFIED_COMPLETE`, tekrar indirmez)
```powershell
uv run --with httpx --with xarray --with h5netcdf --with h5py python scripts/flood_glofas_ewds_acquisition.py smoke --max-wait-seconds 180
```

### 4. Kontrollü Ulusal Çalıştırma / Kesinti Sonrası Devam (`run-loop` / `resume`)
*(Tek işçi kilidi, tek aktif EWDS isteği, duplicate engel, atomik checkpoint ve katı bütçe korumalı)*
```powershell
uv run --with httpx --with xarray --with h5netcdf --with h5py python scripts/flood_glofas_ewds_acquisition.py run-loop --max-packets 12 --max-wait-seconds 600
```
Kesinti sonrası kaldığı paketten (mevcut Request ID'yi tekrar göndermeden) devam etmek için:
```powershell
uv run --with httpx --with xarray --with h5netcdf --with h5py python scripts/flood_glofas_ewds_acquisition.py resume --max-packets 12 --max-wait-seconds 600
```

### 5. Güvenli Durdurma (`stop`)
```powershell
uv run --with httpx --with xarray --with h5netcdf --with h5py python scripts/flood_glofas_ewds_acquisition.py stop
```
