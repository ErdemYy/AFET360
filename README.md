# AFET360

**Yapay Zekâ Destekli Çoklu Afet Risk Öngörü, Erken Uyarı ve Simülasyon Platformu**

*AI-Powered Multi-Hazard Risk Intelligence, Early Warning and Simulation Platform*

AFET360 Türkiye odaklı bir araştırma ve karar destek platformu olarak tasarlanıyor. Birincil araştırma sorusu, meteoroloji ve coğrafi girdilerin Türkiye'de gelecekteki orman yangını tehlikesini değerlendirmeye katkısıdır. İlk pilot için Muğla önerilir. Bilimsel sonuçlar ve resmî uyarılar ayrı kanallarda sunulur.

Phase 0 durumu **CLOSED**. Kullanıcı mimariyi ve Muğla pilotunu kabul etti. Phase 0B **CLOSED**. Phase 1A yerel API, web ve PostgreSQL/PostGIS temelini sunar. Phase 1B teknik incelemeden sonra kabul edildi ve kapatıldı. Phase 1C yerel iş kuyruğu, worker ve scheduler altyapısı kabul edildi ve kapatıldı. Phase 1D ve Phase 1 temel yazılım kapsamı kabul edildi ve kapatıldı. [Güncel durum](docs/PROJECT_STATUS.md)

- [Phase 0 teslim raporu](docs/reports/PHASE_0_REPORT.md)
- [Vizyon](docs/PROJECT_VISION.md) ve [ürün gereksinimleri](docs/PRODUCT_REQUIREMENTS.md)
- [Mimari](docs/SYSTEM_ARCHITECTURE.md) ve [karar kayıtları](docs/adr/README.md)
- [Bilimsel sınırlar](docs/SCIENTIFIC_BOUNDARIES.md) ve [araştırma planı](docs/ML_RESEARCH_PLAN.md)
- [Veri kaynakları](docs/DATA_SOURCES.md), [yönetişim](docs/DATA_GOVERNANCE.md) ve [sözleşmeler](docs/DATA_CONTRACTS.md)
- [Yol haritası](docs/ROADMAP.md), [durum](docs/PROJECT_STATUS.md) ve [geliştirme kuralları](AGENTS.md)

## Yerel çalıştırma

İlk kurulum için PowerShell'de `./scripts/afet360.ps1 bootstrap` çalıştır. Geliştirme ortamını `./scripts/afet360.ps1 dev` ile başlat, `./scripts/afet360.ps1 stop` ile durdur. PostgreSQL volume'u korunur. İlk Phase 1C çalıştırmasında migration ve ayrı worker rolü için yerel operasyon kılavuzunu izle. [Operasyon kılavuzu](docs/OPERATIONAL_RUNBOOK.md)

- Web uygulaması http://127.0.0.1:3000
- API http://127.0.0.1:8000
- OpenAPI arayüzü http://127.0.0.1:8000/docs
- [Araçlar ve işletim komutları](docs/ENVIRONMENT_SETUP.md)
- [Phase 1A teslim raporu](docs/reports/PHASE_1A_REPORT.md)

## Kalite doğrulaması

PowerShell ile `.\scripts\afet360.ps1 verify -Profile Full` çalıştır. [Kalite kapıları](docs/QUALITY_GATES.md) · [CI](docs/CI_CD.md)
