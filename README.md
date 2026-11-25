# AFET360

**Multi-hazard risk intelligence research platform**

*Çoklu afet tehlikesi, risk öngörüsü ve simülasyon için araştırma altyapısı*

AFET360 explores how meteorological forecasts, satellite observations, and geospatial covariates can support reproducible wildfire hazard research in Türkiye. Muğla is the approved pilot region. The platform brings source provenance, forecast-time integrity, and versioned scientific records into one local workflow for later research and decision-support applications.

AFET360, Türkiye’de meteorolojik ve mekânsal girdilerin orman yangını tehlikesi araştırmasına katkısını inceleyen bir platformdur. Muğla pilotu için veri kökenini, zaman ayrımlarını ve yeniden üretilebilir deneyleri aynı altyapıda tutar. [Türkçe proje vizyonu](docs/PROJECT_VISION.md) · [Araştırma protokolü](docs/research/README.md)

[![AFET360 quality](https://github.com/ErdemYy/AFET360/actions/workflows/quality.yml/badge.svg)](https://github.com/ErdemYy/AFET360/actions/workflows/quality.yml)

## Current scope

| Status | Capability |
| --- | --- |
| Accepted · Phase 1 | Local system diagnostics, PostgreSQL/PostGIS, versioned scientific contracts, Alembic migrations, persistent jobs, worker and scheduler, synthetic tests, and quality gates |
| Accepted · Phase 2A | Source registry and readiness API, bounded provider access probes, and local credential configuration |
| Accepted · Phase 2B | Controlled Open-Meteo live forecast pilot at three Muğla sample points and read-only meteorology API (`as_of_eligible=false` preserved) |
| Accepted and closed · Phase 2C | NASA FIRMS VIIRS 375 m uydu termal anomali edinimi ve salt okunur gözlem API'si. Muğla pilotunda üç `EMPTY_VALID` yanıt. `coverage_status=UNKNOWN` ve `as_of_eligible=false`. |
| Accepted · Phase 2D | AFAD erişim probu, USGS katalog pilotu, immutable revizyonlar ve salt okunur katalog API'si |
| Accepted · Phase 2E | Küçük tarihsel FIRMS, Open-Meteo ve ERA5 edinimleri, veri kalitesi ve manifest API'si |
| Accepted · Phase 2F | Bütünleşik kalite doğrulaması ve Muğla OSM TR-48 akademik pilot referansı |
| Accepted · Phase 3A | Muğla research AOI v1, deterministic 10/5 km grids, source point associations and read-only geospatial API |
| Accepted · Phase 3B / 3B-R | Muğla MapLibre çalışma alanı, gömülü kayıt inceleme, vektör altlık, koyu/açık tema ve TR/EN (`dbb6b5bc`) |
| Accepted · Phase 3C Backend | Bounded Muğla Copernicus DEM GLO-30 (6 tiles), `EPSG:32635` 30 m COGs (elevation/slope/aspect/hillshade), 1,042 grid terrain summaries, and read-only `/api/v1/terrain/*` API |
| Accepted · Phase 3C Frontend | MapLibre 3D Terrarium terrain, elevation/slope/aspect/hillshade overlays, contours, Grid Terrain Inspector, point sampling, and SVG elevation profile (Phase 3 closed upon PR #5 merge & Main CI) |
| Planned · Phase 4+ | Wildfire research data acquisition (Phase 4A `NOT_STARTED`), forecasting models, simulations, and research advisories |

[Muğla araştırma coğrafyası](docs/GEOSPATIAL_ARCHITECTURE.md) · [Mekânsal API](docs/GEOSPATIAL_API.md) · [Terrain mimarisi](docs/TERRAIN_ARCHITECTURE.md) · [Terrain API](docs/TERRAIN_API.md) · [Phase 3 nihai kabulü](docs/reports/PHASE_3_FINAL_ACCEPTANCE.md) · [Phase 4A hazırlığı](docs/PHASE_4A_READINESS.md)

Otomatik veri toplama varsayılan olarak kapalıdır. Phase 2C, pozitif sıcak nokta saklamayı izole fixture verisiyle doğruladı. Bilimsel geçerleme, kalibrasyon ve tahmin performansı sonraki araştırma kapılarındadır. [Proje durumu](docs/PROJECT_STATUS.md) · [Yol haritası](docs/ROADMAP.md) · [Phase 2A kabulü](docs/reports/PHASE_2A_ACCEPTANCE.md) · [Phase 2B kabulü](docs/reports/PHASE_2B_ACCEPTANCE.md) · [Phase 2 nihai kabulü](docs/reports/PHASE_2_FINAL_ACCEPTANCE.md) · [Muğla pilot referansı](docs/MUGLA_PILOT_BOUNDARY.md)

## Architecture

```mermaid
flowchart LR
    Browser --> Web["Next.js / MapLibre"]
    Web --> API["FastAPI read-only catalogues"]
    API --> DB[("PostgreSQL / PostGIS")]
    Scheduler --> DB
    Worker --> DB
    Probe["Phase 2A operator probe"] --> Sources["Allowlisted HTTPS sources"]
    Probe --> DB
```

Yerel harita `http://127.0.0.1:3000/` adresinde, bağlantı ve platform durumu `/system` altında açılır. [Harita mimarisi](docs/FRONTEND_ARCHITECTURE.md) · [Phase 3B teslimi](docs/reports/PHASE_3B_REPORT.md)

Python 3.12, FastAPI, Pydantic, SQLAlchemy, Alembic, PostgreSQL/PostGIS, Next.js, React, TypeScript, pnpm, uv, and Docker Compose. Scientific records and operational job/probe records have separate schemas and roles. [System architecture](docs/SYSTEM_ARCHITECTURE.md) · [Decisions](docs/adr/README.md) · [API contracts](docs/API_CONTRACTS.md)

## Data and scientific integrity

Priority research sources include [Open-Meteo](https://open-meteo.com/en/docs), [NASA FIRMS](https://firms.modaps.eosdis.nasa.gov/api/map_key/), [USGS](https://earthquake.usgs.gov/fdsnws/event/1/) and [AFAD](https://deprem.afad.gov.tr/event-service). The [source inventory](docs/DATA_SOURCES.md) tracks documentation, access, licensing, provenance, and future integration gates. Check each product’s license and attribution before reuse.

Observation, publication, availability, retrieval and validity times have distinct meanings. Missing satellite coverage cannot establish a negative fire observation. Forecast inputs, outcomes, and corrections remain separately traceable. [Temporal semantics](docs/TEMPORAL_SEMANTICS.md) · [Scientific boundaries](docs/SCIENTIFIC_BOUNDARIES.md)

## Local development

The documented environment uses Windows PowerShell, WSL 2, Docker Desktop, Python 3.12.16, Node.js 24.22.3, pnpm 11.25.0 and uv 0.13.9. Follow the [setup guide](docs/ENVIRONMENT_SETUP.md) for the locked runtime and the [recovery guide](docs/BACKUP_AND_RECOVERY.md) before updating an existing DB.

```powershell
.\scripts\afet360.ps1 bootstrap
.\scripts\afet360.ps1 dev -Service db
.\.venv\Scripts\python.exe -B scripts/science_db.py upgrade
.\scripts\afet360.ps1 operations-setup
.\scripts\afet360.ps1 dev
.\scripts\afet360.ps1 status
```

[Frontend](http://127.0.0.1:3000/) · [API docs](http://127.0.0.1:8000/docs) · [Operations](http://127.0.0.1:8000/api/v1/operations)

## Verification and maintenance

```powershell
.\scripts\afet360.ps1 verify -Profile Quick
.\scripts\afet360.ps1 verify -Profile Full
.\.tools\bin\graphify.exe query "provider readiness and scientific provenance"
```

[Quality gates](docs/QUALITY_GATES.md) · [CI workflow](docs/CI_CD.md) · [Graphify scope](docs/GRAPHIFY_WORKFLOW.md) · [Working rules](AGENTS.md)

Keep credentials, source archives, model weights, local logs and generated graph artifacts outside version control. Use empty placeholders from `.env.example` and retain provider terms for data derived from licensed sources. [Access policy](docs/DATA_ACCESS_POLICY.md) · [Governance](docs/DATA_GOVERNANCE.md) · [Security](docs/SECURITY_MODEL.md)

## Academic use and responsibility

AFET360 is an academic research and technical development project. Official alerts and experimental outputs are kept separate. Operational emergency decisions should rely on the competent public authorities. Third-party data and software retain their original terms. Source redistribution requires separate authorization.

### Yerel meteoroloji pilotu

API'de `GET /api/v1/weather/status` üç pilot noktanın son edinimini ve 24/48/72 saatlik kapsamını gösterir. Sürekli toplama varsayılan olarak kapalıdır. [Entegrasyon ve kullanım koşulları](docs/OPEN_METEO_INTEGRATION.md) · [Phase 2B raporu](docs/reports/PHASE_2B_REPORT.md)
