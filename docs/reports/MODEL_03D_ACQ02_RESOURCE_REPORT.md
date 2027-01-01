# AFET360 — MODEL-03D-ACQ-02: Paralel ERA5 + EWDS Kaynak ve Disk Raporu

- **Tarih:** 1 Ocak 2027

---

## 1. EWDS Transfer Bütçesi ve Ön Kontrol Sonucu

| Kalem | Değer |
| --- | ---: |
| Onaylı Toplam EWDS Bütçesi (Seçenek A) | **`1,20 GiB`** (`1.288.490.188 B`) |
| Önceki Smoke Transferi (`smoke_2024_07`) | `2,0247 MiB` (`2.123.014 B`, kümülatif sayaçta korundu) |
| Kalan EWDS Transfer Bütçesi | **`1.226,7753 MiB`** (`1.286.367.174 B`) |
| 46 Yıllık Tahmini Sıkıştırılmış Transfer | `~1.097,37 MiB` (`~1,07 GiB` <= `1,20 GiB`) |
| Preflight Boş Disk Alanı (`C:`) | **`19,933 GiB`** (`>= 3,0 GiB` eşiği PASS) |
| Preflight Anlık Peak OS RSS | **`38,633 MiB`** (`<= 2.048 MiB` eşiği PASS) |
| Yeni VIIRS / DEM / GFS / Sentinel-1 İndirmesi | **`0 B`** |

---

## 2. Paralel ERA5 + EWDS Çalışma Kaynak Gereksinimleri

| Süreç | Kimlik / Dizin | Disk Gereksinimi | RAM / CPU | İzolasyon |
| --- | --- | ---: | --- | --- |
| **ERA5 CDS `run-loop`** *(mevcut, PID `34732`)* | `~/.cdsapirc` · `AFET360-Meteorology-MET3\.local\research\meteorology\met3` | `~160 MiB` (`1 GiB` ERA5 alt bütçesi) | `< 150 MiB`, `1` thread | Dokunulmadı |
| **EWDS GloFAS v5 `run-loop`** *(yeni)* | `~/.ewdsapirc` · `.local\research\flood\glofas_v5\` | `~2,20 GiB` (`~1,07 GiB` ZIP + `~1,07 GiB` açılmış `.nc`) | `< 200 MiB`, `<= 2` thread | Ayrı lease, checkpoint, log ve istemci |
| **Toplam Paralel Ayak İzi** | Tamamen ayrık | **`~2,36 GiB`** (`19,93 GiB` boş alan yeterli) | **`< 350 MiB` RAM** | Sıfır çakışma |
