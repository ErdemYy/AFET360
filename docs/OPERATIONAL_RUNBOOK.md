# Yerel operasyon komutları

PostgreSQL volume'unu koru. Mevcut geliştirme ortamında yükseltme öncesinde yerel, Git dışında ve erişimi sınırlı bir PostgreSQL custom-format yedeği al. `pg_restore --list` ile arşivin okunabilirliğini ve bilimsel tabloları denetle. Kurulumda geliştirme DB'sine yalnız ileri migration uygulanır.

```powershell
.\scripts\afet360.ps1 dev -Service db
.\.venv\Scripts\python.exe -B scripts/science_db.py upgrade
.\.venv\Scripts\python.exe -B scripts/science_db.py check
.\scripts\afet360.ps1 operations-setup
.\scripts\afet360.ps1 dev
.\scripts\afet360.ps1 status
```

`operations-setup` ayrı worker login'ini hazırlar. Sır yalnız yok sayılan yerel sır dizinindedir. API ve worker servisleri DB yöneticisiyle çalışmaz. Normal `dev` worker ve scheduler heartbeat'ini başlatır, sentetik iş yürütümünü kapalı tutar. Durum ve iş geçmişi [operasyon API'sinde](http://127.0.0.1:8000/api/v1/operations), uçlar [Swagger](http://127.0.0.1:8000/docs) içindedir.

```powershell
.\scripts\afet360.ps1 operations-smoke
.\.venv\Scripts\python.exe -B -m scripts.operations_smoke --benchmark 100
.\scripts\afet360.ps1 stop -Service scheduler
.\scripts\afet360.ps1 stop -Service worker
```

Smoke ve benchmark kendi geçici DB'lerini ve süreçlerini oluşturur ve kapatır. Benchmark kaynak örneklemesi Windows içindir. Geliştirme DB'sindeki boş operasyonel kuyruğu korumak için bu komutlar tercih edilir. Yerel manuel sentetik smoke özellikle istenirse worker ve scheduler süreçlerini durdurup `dev -Service worker -SyntheticJobs` ve `dev -Service scheduler -SyntheticJobs` ile yeniden aç. Ayrı PowerShell oturumunda `$env:AFET360_SYNTHETIC_JOBS = '1'` işlem değişkeniyle `.\.venv\Scripts\python.exe -B -m afet360_api.operational enqueue --key manual-probe` çalıştırılabilir. Aynı modülün `schedule`, `disable-schedule` ve `cancel` komutları yalnız yerel CLI'dadır. Kontrol sonunda test süreçlerini durdur ve normal `dev` ile opt-in olmadan başlat. [Güvenlik modeli](SECURITY_MODEL.md)

## Phase 1D kalite ve kurtarma

Merkezi verify profilleri, kaynak kontrollü CI ve izole yedekleme provası için ayrı kılavuzlar var. Local Full, kendi test süreci ve test DB’leriyle frontend regresyonunu çalıştırır. [Kalite kapıları](QUALITY_GATES.md) · [Yedekleme ve geri yükleme](BACKUP_AND_RECOVERY.md)
