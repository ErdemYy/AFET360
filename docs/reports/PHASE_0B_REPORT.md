# Phase 0B teslim raporu

**24 Kasım 2026 · Europe/Istanbul**

**Phase 0 CLOSED.** Kullanıcının ACCEPTED kararı kaydedildi. Muğla pilotu, orman yangını tehlikesi araştırması, 24/48/72 saat, TR/EN ve kabul edilen mimari korunuyor. Bilimsel başarı eşikleri aday olarak kaldı.

Phase 0B **CLOSED**. Kullanıcı Phase 0B teslimini ACCEPTED olarak onayladı. WSL 2, Docker CLI, Compose, yerel Linux daemon ve hello-world smoke doğrulandı. Geliştirme ortamı Phase 1'e hazır. Phase 1 başlangıcı açık kullanıcı onayına bağlı. [Proje durumu](../PROJECT_STATUS.md)

## Hesap ve araçlar

Windows hesabı `<local-account>`. Araç kurulumu oturumu yönetici hakları olmadan çalıştı. Windows 11 Home x64, Ryzen 7 7735HS, 8 çekirdek/16 thread, 15,25 GiB RAM, son ortam kontrolünde C: yaklaşık 312,9 GiB boş. Firmware sanallaştırması etkin. [Kurulum ve executable yolları](../ENVIRONMENT_SETUP.md)

| Araç | Sürüm / durum | Köken ve erişim |
| --- | --- | --- |
| Git | 2.56.1.windows.1 | Önceden kurulu WinGet MinGit, PATH |
| Python / py | 3.14.10 | Önceden kurulu varsayılan |
| Python | 3.12.16 | Yeni, uv ile proje içi CPython. Launcher Astral kaydı oluşturuldu. |
| Node.js / npm | 26.13.1 / 11.20.0 | Önceden kurulu Program Files |
| Node.js / npm | 24.22.3 LTS / 11.19.1 | Yeni, doğrulanmış resmî x64 ZIP, proje içi |
| pnpm | 11.25.0 | Önceden var olan Codex fallback. Aynı pnpm paketi Node 24 ile doğrudan doğrulandı. |
| Corepack | PATH'te bulunmadı | pnpm mevcut olduğu için eklenmedi |
| WinGet | 1.29.380 | Önceden kurulu, PATH |
| uv | 0.13.9 | Yeni, resmî WinGet portable paket. WinGet kullanıcı PATH'ine paket yolunu ekledi. Mevcut süreç tam yolu kullandı. |
| Graphify | 0.9.118 | Yeni, uv ile proje kapsamlı. `.tools/bin/graphify.exe`. Sorgu için anyio 4.16.0 aynı araç ortamına eklendi. |
| WSL | 3.0.5.0, çekirdek 6.18.58.1-1, varsayılan 2 | Kullanıcı yönetici adımı sonrası doğrulandı. İlk denetimde kullanıcı dağıtımı yok. |
| Docker Desktop / CLI / Compose | 4.100.1.247138 / 29.9.3 (5457199) / 5.7.1 | Kullanıcı resmî kurucuyla Per-user kurdu. CLI `%LOCALAPPDATA%/Programs/DockerDesktop/resources/bin/docker.exe` üzerinden doğrulandı. |

Docker Desktop otomatik kurucu komutu yürütme politikası tarafından engellendi. Araç yanıtı daha ayrıntılı gerekçe vermedi. WinGet kullanıcı kapsamında `Docker.DockerDesktop` için uygulanabilir kurucu sunmadı. Kullanıcı, resmî kurucu ile **Per-user + WSL 2** kurulumunu tamamladı. `docker context ls` yerel `desktop-linux` context'ini gösterdi. `docker info` daemon başlatma hatası verdi. Desktop `stopped` durumunda ve yerel günlük `WslVirtualMachinePlatformNotEnabled` bildiriyor. Windows CBS `RebootPending=True` saptandı. Kullanıcı Windows'u yeniden başlattı. Ardından yerel `desktop-linux` daemon 29.9.3 Linux olarak yanıt verdi. `docker --context desktop-linux run --rm hello-world` çıkış kodu 0 ve `Hello from Docker!` çıktısı verdi. Resmî smoke imajı Docker Hub'dan çekildi. AFET360 servisi başlatılmadı. [Resmî Docker kurucusu ve lisans koşulları](https://docs.docker.com/desktop/setup/install/windows-install/)

## Graphify ve kapsam

Kurulu CLI yardımı proje kapsamını destekledi. `graphify install --project --platform codex` çalıştı. Skill ve referanslar kurucunun `.codex/skills/graphify/` konumundan Codex'in proje keşif yolu olan `.agents/skills/graphify/` altına taşındı. Skill'e yerel Windows araç yolu eklendi. Otomatik eklenen no-op `.codex/hooks.json` kaldırıldı. AGENTS'deki eski kurallar birebir korundu. Mevcut Codex oturumu kurulumu yeniden yüklemedi. Yeni yerel Codex app-server oturumunda `skills/list`, skill'i repo kapsamında ve etkin olarak doğruladı. İlk graf için yerel, desteklenen build/export yolu kullanıldı.

- **Çıktılar** `graphify-out/graph.json`, `graphify-out/graph.html`, `graphify-out/GRAPH_REPORT.md`, `graphify-out/scope-manifest.json` ve HTML'nin yerel `vis-network-9.1.6.min.js` dosyası. HTML asset'i npm arşiv bütünlüğü ile doğrulandı ve uzak script adresi yerel dosyaya çevrildi.
- **Sonuç** 29 teknik Markdown dosyası, **112 düğüm**, **188 ilişki**. **185 EXTRACTED** doğrudan belge ilişkisi ve **3 INFERRED** yorum ilişkisi. 12 gerekli kavram ve Phase 4 → Phase 2 kanıtlı bağımlılığı doğrulandı.
- **Güvenlik** Graphify'ın kendi detect çıktısı tam izin listesiyle eşleşti. Ortam ve sır dosyaları, kullanıcıya özgü yol içeren eski teslim raporu, cache, Docker volume, raster, veri, model ve önceki graf çıktıları kapsam dışı. Graf girdisi üçüncü taraf semantik sağlayıcıya gönderilmedi. İlk graf dokümantasyon ve mimariyi kapsar.

[Graphify iş akışı](../GRAPHIFY_WORKFLOW.md)

## 24 kabul kontrolü

| # | Kontrol | Sonuç |
| --- | --- | --- |
| 1 | Proje dizini | PASS |
| 2 | Phase 0 kabul ve kapanış | PASS |
| 3 | Başlangıç 32 dosyanın bütünlüğü | PASS |
| 4 | Git | PASS |
| 5 | Python 3.12 | PASS |
| 6 | Node.js 24 LTS | PASS |
| 7 | pnpm | PASS |
| 8 | uv | PASS |
| 9 | Graphify CLI ve sorgu | PASS |
| 10 | Graphify sürümü | PASS |
| 11 | Proje kapsamlı Codex skill | PASS |
| 12 | AGENTS kuralları | PASS |
| 13 | Hassas veri kapsamı | PASS |
| 14 | İlk mimari graf | PASS |
| 15 | Graf çıktıları ve temel kavramlar | PASS |
| 16 | WSL 2 | PASS |
| 17 | Docker CLI | PASS |
| 18 | Docker Compose | PASS |
| 19 | Docker daemon | PASS |
| 20 | Docker smoke | PASS |
| 21 | Açık veri kaynağı riskleri | PASS |
| 22 | Phase 1 başlatılmadı | PASS |
| 23 | Commit ve push yok | PASS |
| 24 | Phase 0B raporu | PASS |

Toplam **24 PASS**. 107 yerel belge bağlantısı doğrulandı. Uygulama, model ve bilimsel doğrulama bu hazırlık aşamasında çalıştırılmadı. [Makinece okunabilir kontroller](../qa/phase-0b/environment-checks.json)

## Dosya bütünlüğü ve değişiklikler

Başlangıçtaki 32 dosya mevcut. **25 dosya byte düzeyinde aynı**, 7 dosyada kapsam içi değişiklik var. Beklenmedik değişiklik ve eksik dosya yok. [SHA-256 manifesti](../qa/phase-0b/file-integrity-manifest.json)

| Değişen başlangıç dosyası | Neden |
| --- | --- |
| `.gitignore` | Proje kapsamlı araç kopyalarını, cache ve runtime'ları Git dışında tutma |
| `AGENTS.md` | Doğrulanmış sorgu ve kapsam kuralları. İlk bölüm SHA-256 ile aynı. |
| `README.md` | Phase 0 kapanışı ve güncel durum bağlantısı |
| `docs/PROJECT_STATUS.md` | Phase 0 kabulü ve Phase 0B sonucu |
| `docs/GRAPHIFY_WORKFLOW.md` | Kurulu Graphify, ilk graf ve güncelleme yöntemi |
| `docs/DEVELOPMENT_PROTOCOL.md` | Phase 0B ortam ve teslim kaydı |
| `docs/RISK_REGISTER.md` | AFAD TLS tanısı, FIRMS MAP_KEY adımı, gözlem/etiket riski ve ortam kapısı |

Yeni teslimler `.graphifyignore`, `docs/ENVIRONMENT_SETUP.md`, bu rapor, `docs/qa/phase-0b/environment-checks.json` ve `docs/qa/phase-0b/file-integrity-manifest.json`.

Graphify kurucusundan taşınan kalıcı dosyalar `.agents/skills/graphify/SKILL.md`, `.graphify_version` ve `references/` altında `add-watch.md`, `exports.md`, `extraction-spec.md`, `github-and-merge.md`, `hooks.md`, `query.md`, `transcribe.md`, `update.md`. Araç runtime/cache ve yerel Phase 0B doğrulama dosyaları `.tools/` altında Git dışındadır.

## Açık işler, Git ve Phase 1

- Docker ve WSL 2 doğrulamaları tamamlandı. Phase 0B'nin kullanıcı incelemesi ve Phase 1 başlangıç onayı açık. [Ortam kurulumu](../ENVIRONMENT_SETUP.md)
- Graphify'ın yerel grafı ve sorgusu hazır. Skill'i komut olarak yüklemek için AFET360 kökünde yeni Codex oturumu açılabilir. Mevcut graf üzerinden mimari soru için `$graphify query "AFET360 pilot veri zinciri"`.
- AFAD TLS, FIRMS erişimi ve veri/arşiv araştırma kapıları korunuyor. [Risk kaydı](../RISK_REGISTER.md)

Git `main` dalı henüz commitsiz. Index boş, dosyalar untracked ve remote yok. İlk commit ayrı onaya bağlıdır. Phase 0B **CLOSED**. Kullanıcı Phase 0B teslimini ACCEPTED olarak onayladı. Phase 1 ayrı açık onay ister.
