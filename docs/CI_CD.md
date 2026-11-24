# GitHub Actions kalite doğrulaması

`.github/workflows/quality.yml` main push ve pull request için Ubuntu 24.04 işini tanımlar. Token izni `contents: read`. Checkout kimlik bilgilerini çalışma ağacında bırakmaz. Git geçmişi sır taraması için alınır. Action sürümleri upstream tam commit SHA’larıyla sabit. uv, Python, Node ve pnpm sürümleri sabit, kurulum frozen lockfile üzerinden, runner önbelleği kapalı. [GitHub Actions güvenli kullanım](https://docs.github.com/en/actions/reference/security/secure-use)

Runner sentetik parolaları yeni ve Git dışında kalan dosyalara üretir. Compose aynı pinned PostGIS imajını ve sağlık kontrolünü kullanır. Boş runner DB’sinde migration ve worker login kurulumu yapılır. Entegrasyon ve tarayıcı testleri bu runner DB sunucusunda benzersiz test veritabanları açar. PostgreSQL bootstrap ve yedek rollerini doğrulayan ek konteyner tmpfs ile izole çalışır. İşçi ve tarayıcı eşzamanlılığı birer süreçle sınırlandırılmıştır.

Linux’ta Chromium kurulur. Windows yerel kullanımında Edge varsayılandır. Ortak Python runner test adımlarını aynı sırada çalıştırır. PowerShell, yerel komutları ve çalışan geliştirme servislerini yönetir. Workflow yalnız makine okunabilir `results.json` çıktısını saklar. Ayrıntılı komut logları, yedek, ortam ve test kimlik bilgileri artifact’a girmez. [Kalite kapıları](QUALITY_GATES.md)

Yerel doğrulama sonucu teslim raporunda kesindir. Gerçek Actions yürütümü için ayrı uzak repo ve yetkili run gerekir. [Teslim](reports/PHASE_1D_REPORT.md)
