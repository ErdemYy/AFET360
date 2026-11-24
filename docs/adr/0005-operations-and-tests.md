# ADR 0005 — Geliştirme ortamı, CI ve doğrulama

**Durum** Önerildi.

Git ve GitHub Actions. Yerel PostGIS için tekrar edilebilir Docker Compose, Windows 11 Home'da WSL2 arka ucu gereksinimi incelenir. Windows kurulumunda Docker, WSL ve uv henüz hazır görünmüyor. Kullanıcı izin verirse Phase 1 kurulum öncesinde WSL/Docker gereksinimleri ve lisansı doğrulanır. Alternatif Windows native PostgreSQL/PostGIS, Python venv ve proje klasöründe Web runtime. Yerel DB ayarları prod bağlantısından ayrılır. CI Linux Compose/PostGIS ve Windows Python import/build smoke ile platform farkını görünür kılar.

Yapılandırılmış log ilk seçim. OpenTelemetry dağıtık trace veya çapraz işçi gözlemi gerektiğinde. Pytest, Vitest ve Playwright bakım sınırlarına göre. API contract, geospatial validation, veri kalitesi ve bilimsel metrikleri ayrı işler. Provider canlı smoke default CI'da koşmaz. Olası sırların yalnız ilgili işte güvenli sağlanması gerekir. [Docker Windows gereksinimleri](https://docs.docker.com/desktop/setup/install/windows-install/) · [Test stratejisi](../TEST_STRATEGY.md)
