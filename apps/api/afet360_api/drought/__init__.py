"""AFET360 DROUGHT-0: Turkiye National Drought Research Module Foundation.

Provides strictly typed scientific contracts, 12-concept drought taxonomy,
fail-closed source registry, 37-variable physical semantics registry,
SPI/SPEI/flash/compound indicator methodology registry, readiness guards,
and read-only /api/v1/drought/* endpoints.

Scientific boundaries:
- MODEL_NOT_TRAINED / NOT_MODEL_READY / baseline_frozen=false
- operational_drought_declaration=false / official_drought_declaration=false / forecast_active=false
- Zero fabricated SPI/SPEI values; zero bulk downloads in DROUGHT-0.
"""

from __future__ import annotations

DROUGHT_MODULE_VERSION = "drought0.foundation.v1"
