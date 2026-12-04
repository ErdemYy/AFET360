"""EQ-BE3 Atomic & Idempotent ESHM20 Numerical Hazard Persistence CLI.

Persists verified ESHM20 numerical hazard curves and native-grid COG rasters
from `.local/research/earthquake/hazard/eshm20-v2021/eshm20_numerical_bundle.json`
into the isolated PostGIS runtime (`afet360_eq_runtime`).
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

from sqlalchemy import create_engine

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "apps" / "api") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from afet360_api.earthquake.eshm20 import persist_eshm20_numerical_bundle  # noqa: E402

DEFAULT_BUNDLE_DIR = (
    REPO_ROOT / ".local" / "research" / "earthquake" / "hazard" / "eshm20-v2021"
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Persist ESHM20 numerical hazard bundle to PostGIS")
    parser.add_argument(
        "--database-url",
        default=os.environ.get(
            "AFET360_EQ_OWNER_DATABASE_URL",
            "postgresql+psycopg://afet360_owner:localdev@127.0.0.1:55439/afet360_eq_runtime",
        ),
    )
    parser.add_argument("--bundle-dir", type=Path, default=DEFAULT_BUNDLE_DIR)
    args = parser.parse_args()

    bundle_path = args.bundle_dir / "eshm20_numerical_bundle.json"
    if not bundle_path.is_file():
        raise FileNotFoundError(f"ESHM20 numerical bundle not found: {bundle_path}")

    bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
    engine = create_engine(args.database_url)
    try:
        with engine.begin() as conn:
            result = persist_eshm20_numerical_bundle(
                conn, bundle, bundle_dir=args.bundle_dir
            )
    finally:
        engine.dispose()

    print(json.dumps({"status": "PERSISTED", **result}, indent=2))


if __name__ == "__main__":
    main()
