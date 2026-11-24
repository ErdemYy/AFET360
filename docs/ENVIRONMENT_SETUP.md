# AFET360 geliştirme ortamı

Kapsam Phase 0B. AFET360 kökü `<repo>`. Windows 11 Home x64, Ryzen 7 7735HS (8 çekirdek ve 16 thread), 15,25 GiB RAM. Sanallaştırma firmware düzeyinde etkin.

## Araçları seçme

Depo kökünden aşağıdaki yollar mevcut oturum için yeterlidir. `.tools/` Git ve graf kapsamı dışındadır. Node ve Python'un mevcut sistem varsayılanları korunur.

```powershell
$afetRoot = (Get-Location).Path
$afetTools = Join-Path $afetRoot '.tools'
$afetPython = Join-Path $afetTools 'python/cpython-3.12.16-windows-x86_64-none/python.exe'
$afetNode = Join-Path $afetTools 'node/node-v24.22.3-win-x64/node.exe'
$afetUv = Join-Path $env:LOCALAPPDATA 'Microsoft/WinGet/Packages/astral-sh.uv_Microsoft.Winget.Source_8wekyb3d8bbwe/uv.exe'
$afetGraphify = Join-Path $afetTools 'bin/graphify.exe'
& $afetPython --version
& $afetNode --version
& $afetUv --version
& $afetGraphify --version
```

| Araç | Kurulum ve kullanım |
| --- | --- |
| Python | uv managed CPython 3.12.16 proje içinde. `py -0p` onu Astral/CPython olarak da listeler. Önceki CPython 3.14.10 varsayılan. |
| Node.js / npm | Proje içi Node v24.22.3 Windows x64 ZIP, resmî SHA-256 doğrulamasıyla. npm 11.19.1 arşivle geldi. Program Files Node v26.13.1 ve npm 11.20.0 korundu. |
| pnpm | Codex çalışma ortamındaki 11.25.0 hazır. Fallback komutu kendi Node'unu kullanır. Node 24 ile aynı paket doğrudan çağrılarak sürüm denetlendi. Corepack PATH'te yok ve gerekli görülmedi. |
| uv | WinGet `astral-sh.uv` 0.13.9 kullanıcı kapsamı. WinGet kullanıcı PATH'ine mevcut paket dizinini ekledi. Açık oturum aynı PATH'i otomatik almayabilir. Tam yol ile çalışır. |
| Graphify | uv tool `graphifyy` 0.9.118, proje içindeki Python 3.12 üzerinde. Grafik CLI için doğrudan executable yolu kullanılır. |

Bu makinede Codex pnpm paketini Node 24 ile kullanmak için:

```powershell
$afetPnpmFallback = (Get-Command pnpm -ErrorAction Stop).Source
$afetPnpmJs = [IO.Path]::GetFullPath((Join-Path (Split-Path $afetPnpmFallback) '../../node/node_modules/pnpm/bin/pnpm.mjs'))
& $afetNode $afetPnpmJs --version
```

uv proje araç listesini görüntülemek için:

```powershell
$env:UV_TOOL_DIR = Join-Path $afetTools 'uv-tools'
$env:UV_TOOL_BIN_DIR = Join-Path $afetTools 'bin'
& $afetUv tool list
```

## WSL 2 ve Docker

Windows uyumlu ve sanallaştırma etkin. Docker Desktop'ın WSL arka ucu en az WSL 2.1.5 ister. İlk WSL etkinleştirmesi yönetici işlemi. Yönetici PowerShell'de `wsl --install --no-distribution` çalıştırılır ve Windows isterse kullanıcı yeniden başlatır. Ardından `wsl --version`, `wsl --status` ve `wsl --list --verbose` ile kontrol edilir. Docker Desktop kendi dağıtımını kurar. Başka bir dağıtım zorunlu değildir. Kullanıcı etkinleştirmesinden sonra WSL 3.0.5.0, çekirdek 6.18.58.1-1 ve varsayılan sürüm 2 doğrulandı. [Microsoft WSL kurulumu](https://learn.microsoft.com/en-us/windows/wsl/install) · [Docker WSL gereksinimleri](https://docs.docker.com/desktop/features/wsl/)

Docker Desktop için resmî Windows x64 kurucusunun **Per-user** ve **WSL 2** seçenekleri uygundur. Lisans kişisel ve eğitim kullanımını, ayrıca belgede belirtilen küçük işletme ve ticari olmayan açık kaynak koşullarını kapsar. İlk açılışta kullanıcı sözleşmeyi inceler ve onaylar. Bu makinede bu sürüm kullanıcı kapsamında kuruldu. İlk açılış Virtual Machine Platform ön koşulunda durdu. Kullanıcı Windows'u yeniden başlattıktan sonra yerel Linux daemon ve hello-world smoke doğrulandı. Phase 1 hedefi Docker VM tarafında başlangıç için yaklaşık 4 GiB bellek ve 4 CPU, gerekirse doğrulanmış proje/host bütçesiyle ayarlama. Başka dağıtımların iş yükü varsa global WSL kaynak ayarı ayrıca değerlendirilir. [Kurulum](https://docs.docker.com/desktop/setup/install/windows-install/) · [Lisans](https://docs.docker.com/subscription/billing/desktop-license/)

Kullanıcı yeniden başlattıktan sonra Docker Desktop açılır. Doğrulama sırası `docker --version`, `docker compose version`, `docker context ls`, `docker --context desktop-linux info` ve yerel Linux context doğrulandığında `docker --context desktop-linux run --rm hello-world`. Yalnız düşük maliyetli smoke kullanılır. Başka projelerin container/volume verilerine dokunulmaz. Güncel sonuçlar [Phase 0B raporunda](reports/PHASE_0B_REPORT.md).

## Phase 1A işletimi

Komutları PowerShell'de proje kökünden çalıştır. Bootstrap `uv sync --locked` ve `pnpm install --frozen-lockfile` kullanır. Daha önce oluşturulan geliştirme sırları değişmez. `.env`, `.local/secrets` ve servis logları Git dışında kalır. Makineye özel araçları mevcut terminalden erişilebilir kılmak için yukarıdaki proje yolları veya PATH kullanılır.

| Komut | İşlev |
| --- | --- |
| `./scripts/afet360.ps1 bootstrap` | Kilitli bağımlılıkları kur ve yerel sırları ilk kez üret |
| `./scripts/afet360.ps1 dev` | DB, API ve web'i aç ve HTTP kontrollerini bekle |
| `./scripts/afet360.ps1 status` | Compose servisi ile sahipliği doğrulanan süreçleri göster |
| `./scripts/afet360.ps1 stop` | Yalnız AFET360 süreçlerini durdur, veriyi koru |
| `./scripts/afet360.ps1 test` | Pytest ve Vitest |
| `./scripts/afet360.ps1 lint` | Ruff ve ESLint |
| `./scripts/afet360.ps1 typecheck` | Mypy ve TypeScript |
| `./scripts/afet360.ps1 build` | Next.js production derleme kontrolü |
| `./scripts/afet360.ps1 database-check` | Uygulama rolü, PostgreSQL, PostGIS ve mekânsal SQL |

Kesinti doğrulamasında `-Service api`, `-Service web` veya `-Service db` tek bir AFET360 servisini hedefler. Çakışmada mevcut süreç kapatılmaz. Varsayılan portlar web 3000, API 8000 ve DB 55432. Yeni API portu kullanılırsa `AFET360_API_PORT` ile `AFET360_WEB_API_BASE_URL` birlikte ayarlanır.

## Phase 1D doğrulanmış çalışma zinciri

Windows 11 ve WSL 2 ile Docker Desktop Linux context. Python 3.12.16, Node 24.22.3, pnpm 11.25.0 ve uv 0.13.9. Compose digest sabitlenmiş PostgreSQL 17 / PostGIS 3.6 imajı kullanır. Bootstrap uv locked ve pnpm frozen lockfile üzerinden çalışır.

| İşlem | Komut veya yol |
| --- | --- |
| İlk kurulum | scripts/afet360.ps1 bootstrap, ardından DB, ileri migration, operations-setup |
| Günlük başlangıç/durum/kapanış | scripts/afet360.ps1 dev, status, stop |
| Yalnız worker veya scheduler | dev veya stop ile -Service worker veya scheduler |
| Hızlı ve kapsamlı kalite | verify -Profile Quick veya Full |
| Sır ve bağımlılık denetimi | verify -Profile Security |
| İzole geri yükleme | verify -Profile Integration |

Migration ve araç ayrıntıları [operasyon kılavuzunda](OPERATIONAL_RUNBOOK.md). Health 503 ise Docker Compose durumunu ve yalnız proje içi logları incele. Build veya tarayıcı hatasında aynı çıktıyı ezmeden yeni .local kalite diziniyle tekrar et. Port çakışmasında mevcut sürecin sahipliğini doğrula.

## Phase 2A yerel sağlayıcı incelemesi

Mevcut geliştirme DB migration head’e güncellenir. Uygulama API’si yeniden başlatılır. Ürün anahtarlarına ihtiyaç duyulduğunda .env.example’daki AFET360_ adları kullanılır. Yerel gerçek .env Git ve Graphify dışında kalır. İsteğe bağlı prob komutları tek izinli kaynağa ve tek denemeye yönelir. [Operatör kılavuzu](PROVIDER_READINESS.md)
