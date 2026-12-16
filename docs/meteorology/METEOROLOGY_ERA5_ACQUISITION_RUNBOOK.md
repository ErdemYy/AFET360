# AFET360 — Meteoroloji ERA5 Daily Statistics Edinim Runbook'u

**Kapsam:** `derived-era5-single-levels-daily-statistics` (`DOI: 10.24381/cds.4991cf48`), Türkiye `0,25°` bbox `(42.25, 25.5, 35.75, 45.0)` (`27×79 = 2.133` dikdörtgen hücre / `1.467` Türkiye kesişen hücre).

## 1. Güvenlik ve Bütçe Kuralları
- **Varsayılan Dry-Run:** Hiçbir komut `--approve-real-acquisition` bayrağı verilmeden dış CDS isteği göndermez veya dosya indirmez.
- **Tek Eşzamanlı İstek:** ECMWF servis koruma kuralları gereği aynı anda yalnızca `1` aktif CDS isteği (`QUEUED`/`RUNNING`) yürütülür.
- **TLS Doğrulaması:** `verify=True` daima zorunludur.
- **Bütçe:** Toplam `1,25 GiB` (`1,00 GiB` ERA5 çekirdek + `150 MiB` GHCN). Kalıcı defter `.local/research/meteorology/met3/era5_transfer_ledger.json` önceki `75.273.766 B` transferi devralır.
- **3/3 Smoke Kapısı:** `smoke_tmax_2024_07`, `smoke_tmin_2024_07`, `smoke_prcp_2024_07` doğrulanmadan ulusal `submit` engellenir.

## 2. Yerel CLI Komutları

```powershell
# 1. 35 yıllık mantıksal/fiziksel planı oluştur (0 B dry-run)
python scripts/meteorology_era5_acquisition.py plan

# 2. Güncel durum, smoke kapısı ve transfer defterini görüntüle
python scripts/meteorology_era5_acquisition.py status

# 3. Mevcut yerel dosyaları streaming SHA-256 + grid + tarih kimliğiyle doğrula
python scripts/meteorology_era5_acquisition.py verify

# 4. Kuyruktaki mevcut CDS isteğini kurtar / yokla (gerçek indirme için --approve-real-acquisition)
python scripts/meteorology_era5_acquisition.py resume --approve-real-acquisition --wait-seconds 120

# 5. Eksik smoke testlerini tek eşzamanlı yürüt
python scripts/meteorology_era5_acquisition.py smoke-test --approve-real-acquisition --wait-seconds 180

# 6. 3/3 smoke PASS sonrası tek bir ulusal paketi gönder
python scripts/meteorology_era5_acquisition.py submit --package-id era5_tr_tmax_2024 --approve-real-acquisition --wait-seconds 180

# 7. Sır ve kişisel yol içermeyen temiz manifest dışa aktar
python scripts/meteorology_era5_acquisition.py export-manifest --output .local/research/meteorology/met3/clean_manifest.json
```

## 3. Bağımsız Google Colab Oturumu
- Notebook: `notebooks/AFET360_Meteorology_ERA5_Acquisition_Colab.ipynb`
- Drive Dizini: `MyDrive/AFET360_Meteorology_Outputs/` (Wildfire `AFET360_Cloud_Outputs/` ile kesinlikle çakışmaz).
- Kimlik Bilgisi: Colab Secrets içine `CDSAPI_KEY` (ve isteğe bağlı `CDSAPI_URL`) tanımlanır; notebook çıktısına yazdırılmaz.
- Varsayılan `APPROVE_REAL_ACQUISITION = False` olduğu için `Runtime → Run all` güvenlidir (`0 B` transfer). Gerçek oturum için önce `ACQUISITION_MODE = 'SMOKE_ONLY'` ve `APPROVE_REAL_ACQUISITION = True` ile 3/3 smoke doğrulaması tamamlanır, ardından `NATIONAL_PRODUCTION` moduna geçilir.
