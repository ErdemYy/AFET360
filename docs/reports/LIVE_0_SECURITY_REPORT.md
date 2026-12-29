# AFET360 — LIVE-0 ve INTEGRATION-03 Güvenlik Raporu

**Tarih:** 29 Aralık 2026  
**Güvenlik Kapısı Sonucu:** `scripts.quality Security` **4/4 PASS** (`gitleaks` 0 bulgu, `uv-audit` 0, `pnpm-audit` 0, `actionlint` 0).

---

## 1. Canlı Veri Edinim Güvenlik Kontrolleri

- **Zorunlu TLS Doğrulaması:** `LiveHttpConfig(verify_tls=False)` fail-closed `ValueError` fırlatır; tüm HTTP istekleri `httpx.Client(verify=True)` ile yürütülür.
- **Kimlik Bilgisi ve Sır Koruması:** Hiçbir API anahtarı, token veya parola Git'e, loglara veya test çıktılarına yazılmamıştır. `AUTH_REQUIRED` kaynaklar (`wf_nasa_firms_viirs_nrt`, `fl_nasa_gpm_imerg`, `dr_era5_land_monthly`, `fl_glofas_ewds` vb.) fail-closed `SourcePermissionError` ile engellenir.
- **Transfer ve Disk Bütçe Kilidi:** Pilot başına `10 MiB`, oturum başına `30 MiB` sert limit (`TransferBudgetExceededError`) ve disk kapasite kapısı (`check_scheduler_disk_gate`, `>= 5 GiB` boş alan).
- **Tekil Çalışma Lease (`SingleRunLease`):** `O_CREAT | O_EXCL` atomik kilit dosyası ile eşzamanlı üst üste binen edinim engellenir (`SingleRunLeaseError`).
- **Scheduler Kapalı Varsayılanı:** `LIVE_SCHEDULER_ACTIVE = False`; arka plan indirici veya otomatik zamanlayıcı etkin değildir.
- **En Az Yetkili Veritabanı Rolleri & İzolasyon:**
  - `afet360_app`: yalnızca `SELECT` (`DELETE=False`).
  - `afet360_importer`: `NOLOGIN`, `NOSUPERUSER`, `DELETE=False`.
  - Tüm provisioning/import scriptleri `afet360_test_*` veritabanı adı kilidi uygular; kalıcı kullanıcı DB'lerine ve Wildfire Kaggle/Drive hattına 0 temas.
- **Salt Okunur API Yüzeyi:** Tüm 742 mevcut + 6 eklemeli `/api/v1/live/*` = `748` endpoint yalnızca `GET` kabul eder (`0` mutasyon rotası).
