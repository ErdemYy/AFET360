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

## Open-Meteo tek seferlik yerel pilot

Mevcut veritabanı için önce `python -m scripts.science_db upgrade` ve `python -m scripts.science_db check` kullan. Worker oturumunda pilotu açıkça etkinleştir. Varsayılan üç noktanın her biri için ayrı anahtar kullan. Aşağıdaki örnek bir nokta için tek istek yapar.

```powershell
$env:AFET360_OPEN_METEO_PILOT_ENABLED = 'true'
$env:AFET360_OPEN_METEO_SCHEDULE_ENABLED = 'false'
.\scripts\afet360.ps1 stop -Service worker
.\scripts\afet360.ps1 dev -Service worker
.\.venv\Scripts\python.exe -m afet360_api.operational enqueue-weather --location mugla-central --key pilot:central:001
```

Sonucu operasyon işleri ve `/api/v1/weather/status` üzerinden kontrol et. Ham yanıt gerekiyorsa tek seferlik işe `--retain-raw` eklenebilir. Tamamlanınca pilot bayrağını false yapıp worker'ı yeniden başlat. API ve scheduler kendi süreç ortamlarını kullanır.

6 saatlik schedule açıkça pilot ve schedule bayrakları true iken `schedule-weather --location <pilot-kimliği>` komutuyla tanımlanır. Her nokta için tek tanım oluştur. Worker ile scheduler yeniden başlatıldığında ortam bayrakları etkinleşir. Durdurmak için `disable-schedule <uuid>` kullan ve schedule bayrağı false ile scheduler'ı yeniden başlat. Birikmiş tek seferlik işler `cancel <uuid>` ile iptal edilebilir. [Erişim ve lisans](OPEN_METEO_INTEGRATION.md)

## NASA FIRMS tek seferlik yerel pilot (Phase 2C)

Yerel `.env` dosyasında `AFET360_NASA_FIRMS_MAP_KEY` tanımlı olmalıdır. Tek seferlik Muğla pilot işi için `AFET360_NASA_FIRMS_PILOT_ENABLED=true` ve `AFET360_NASA_FIRMS_SCHEDULE_ENABLED=false` ile worker başlatılıp `.\.venv\Scripts\python.exe -B -m afet360_api.operational enqueue-firms --source VIIRS_NOAA20_NRT --day-range 1 --key firms:pilot:001` çalıştırılır (ham saklama gerekirse `--retain-raw`). İşlem bitince pilot bayrağı `false` ile worker yeniden başlatılır. 3 saatlik schedule yalnız açık opt-in ile `schedule-firms --source <VIIRS_SOURCE>` üzerinden tanımlanır ve ham veri tutmaz. [NASA FIRMS entegrasyonu](NASA_FIRMS_INTEGRATION.md)

## Tek seferlik katalog ve tarihsel planlar

```powershell
.\.venv\Scripts\python.exe -m scripts.earthquake_pilot
.\.venv\Scripts\python.exe -m scripts.historical_pilot firms-marmaris-standard
.\.venv\Scripts\python.exe -m scripts.historical_pilot mugla-historical-forecast
.\.venv\Scripts\python.exe -m scripts.historical_pilot mugla-era5-reanalysis
```

Komutlar proje PostgreSQL'inde kullanılır. Tek iş anahtarı ve tek deneme uygulanır. Başarılı komutun tekrarı yeni ağ isteği yapmaz. Kontrollü başarısızlık yeniden edinim planı incelemesine bırakılır. FIRMS anahtarı ortamdan okunur ve komut satırına yazılmaz. [Sınırlar](DATA_ACCESS_POLICY.md)

## Muğla geospatial üretimi

Migration öncesi PostgreSQL custom yedek alıp izole hedefte doğrula. Yönetim komutları yerel kabul edilmiş dosya ile çalışır. Üretim mevcut bilimsel satırları korur. Doğrulama uygulama oturumunda salt okunur yürür.

```powershell
$boundary = '.local/phase-2-def/mugla-reference.geojson'
.\scripts\afet360.ps1 geospatial -SpatialAction validate -BoundaryPath $boundary
.\.venv\Scripts\python.exe -m scripts.science_db upgrade
.\scripts\afet360.ps1 geospatial -SpatialAction generate -BoundaryPath $boundary
.\scripts\afet360.ps1 geospatial -SpatialAction verify -BoundaryPath $boundary
```

Aynı girdilerle grid kimliği ve manifest içeriği korunur. Yerel JSON kanıtı veya yedek içeriği Git'e eklenmez. [Geospatial mimari](GEOSPATIAL_ARCHITECTURE.md)
