"""Interactive NASA AppEEARS VNP13A1.002 CLI (secure login, pilot parity check, production run).

Never prints or logs passwords or tokens. Never touches .env EARTHDATA_TOKEN or VIIRS/CDS/GFS.
"""

from __future__ import annotations

import argparse
import getpass
import json
from pathlib import Path

from afet360_api.wildfire.appeears_client import (
    DEFAULT_APPEEARS_TOKEN_PATH,
    appeears_login_with_basic,
    load_appeears_token,
    run_appeears_ndvi_pilot,
    run_appeears_ndvi_production,
)
from afet360_api.wildfire.grid import load_mugla_context
from afet360_api.wildfire.vegetation_aoi import check_appeears_auth_status


def main() -> None:
    parser = argparse.ArgumentParser(description="AFET360 NASA AppEEARS VNP13A1.002 NDVI CLI")
    parser.add_argument("command", choices=["login", "status", "pilot", "run", "pilot-and-run"])
    parser.add_argument("--base-dir", type=Path, default=Path(".local/research/wildfire"))
    parser.add_argument("--token-path", type=Path, default=DEFAULT_APPEEARS_TOKEN_PATH)
    parser.add_argument("--timeout-seconds", type=float, default=1200.0)
    args = parser.parse_args()

    if args.command == "login":
        username = input("NASA Earthdata kullanici adi: ").strip()
        password = getpass.getpass("NASA Earthdata parolasi (ekranda gorunmez): ")
        res = appeears_login_with_basic(
            username=username, password=password, token_path=args.token_path
        )
        print(json.dumps(res, indent=2))
        return

    if args.command == "status":
        tok = load_appeears_token(args.token_path)
        st = check_appeears_auth_status(tok)
        print(json.dumps({"token_file_exists": args.token_path.is_file(), **st}, indent=2))
        return

    ctx = load_mugla_context()
    if args.command == "pilot":
        res = run_appeears_ndvi_pilot(
            ctx=ctx,
            base_dir=args.base_dir,
            token_path=args.token_path,
            timeout_seconds=args.timeout_seconds,
        )
        print(json.dumps(res, indent=2))
        return

    if args.command == "run":
        res = run_appeears_ndvi_production(
            ctx=ctx,
            base_dir=args.base_dir,
            token_path=args.token_path,
            timeout_seconds_per_task=args.timeout_seconds,
        )
        print(json.dumps(res, indent=2))
        return

    if args.command == "pilot-and-run":
        pilot_res = run_appeears_ndvi_pilot(
            ctx=ctx,
            base_dir=args.base_dir,
            token_path=args.token_path,
            timeout_seconds=args.timeout_seconds,
        )
        print(json.dumps({"stage": "pilot", "result": pilot_res}, indent=2), flush=True)
        if not pilot_res.get("parity_passed"):
            print(
                json.dumps(
                    {
                        "stage": "production_skipped",
                        "reason": "Pilot parity did not pass or timed out; production not started.",
                    }
                ),
                flush=True,
            )
            return
        prod_res = run_appeears_ndvi_production(
            ctx=ctx,
            base_dir=args.base_dir,
            token_path=args.token_path,
            timeout_seconds_per_task=args.timeout_seconds,
        )
        print(json.dumps({"stage": "production", "result": prod_res}, indent=2), flush=True)


if __name__ == "__main__":
    main()
