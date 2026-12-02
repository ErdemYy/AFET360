"""Portable AFET360 Cloud Acquisition CLI (`scripts/wildfire_cloud_acquire.py`).

Platform-independent (Linux / Colab / Kaggle / Windows).
Default execution mode is DRY_RUN / SYNTHETIC.
Controlled real pilot (`APPROVED_REAL_PILOT`) requires an explicit verified pilot plan
(3-5 pairs, <= 1 GiB total transfer), `--user-approved`, `EARTHDATA_TOKEN`, and an
isolated real-pilot storage directory. Unlimited bulk real acquisition remains BLOCKED.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import tempfile

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "apps" / "api") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from afet360_api.science.common import DataOrigin  # noqa: E402
from afet360_api.wildfire.cloud_contracts import (  # noqa: E402
    CloudPlatform,
    ExecutionMode,
    ShardBudget,
)
from afet360_api.wildfire.cloud_production import (  # noqa: E402
    ProductionDriveStore,
    SOURCE_EXECUTION_PROFILES,
    compute_remaining_inventory,
)
from afet360_api.wildfire.cloud_real_pilot import (  # noqa: E402
    RealPilotBlockedError,
    RealPilotCheckpointError,
    export_real_pilot_bundle,
    import_real_pilot_to_quarantine,
    load_real_pilot_plan,
    run_real_cloud_pilot,
    verify_earthdata_authentication,
)
from afet360_api.wildfire.cloud_runner import (  # noqa: E402
    CloudCheckpointStore,
    LocalFilesystemAdapter,
    RealCloudAcquisitionBlockedError,
    export_shard_bundle,
    generate_synthetic_cloud_fixture,
    import_bundle_to_archive,
    plan_package_shards,
    run_cloud_shard,
)
from afet360_api.wildfire.cloud_security import (  # noqa: E402
    BundleSecurityError,
    resolve_cloud_secrets,
    validate_and_inspect_bundle_zip,
)
from afet360_api.wildfire.package_runner import build_package_plan  # noqa: E402


def _default_aoi_path() -> Path:
    return REPO_ROOT / ".local" / "phase-2-def" / "mugla-reference.geojson"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="AFET360 Portable Cloud Acquisition CLI (Synthetic + Controlled Real Pilot)"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list", help="List all 31 logical Phase 4A acquisition packages")

    p_status = sub.add_parser("status", help="Inspect portable cloud checkpoint status")
    p_status.add_argument(
        "--storage-dir",
        type=Path,
        default=REPO_ROOT / ".local" / "cloud_prep" / "synthetic_workspace",
    )

    p_dry = sub.add_parser("dry-run", help="Plan and dry-run one shard (0 B transfer)")
    p_dry.add_argument("--package", default="pkg-04")
    p_dry.add_argument("--shard-index", type=int, default=1)
    p_dry.add_argument("--pilot-plan", type=Path, default=None)

    p_plan = sub.add_parser(
        "plan-shard", help="Show versioned shard breakdown for a package"
    )
    p_plan.add_argument("--package", default="pkg-04")
    p_plan.add_argument("--max-pairs", type=int, default=10)
    p_plan.add_argument("--max-gib", type=float, default=1.0)

    p_run = sub.add_parser(
        "run-shard",
        help="Run one shard (default SYNTHETIC; APPROVED_REAL_PILOT requires --pilot-plan + --user-approved)",
    )
    p_run.add_argument("--package", default="pkg-04")
    p_run.add_argument("--shard-id", default="pkg-04-s001")
    p_run.add_argument(
        "--mode",
        choices=[m.value for m in ExecutionMode],
        default=ExecutionMode.SYNTHETIC.value,
    )
    p_run.add_argument(
        "--storage-dir",
        type=Path,
        default=REPO_ROOT / ".local" / "cloud_prep" / "synthetic_workspace",
    )
    p_run.add_argument("--max-pairs", type=int, default=10)
    p_run.add_argument("--user-approved", action="store_true")
    p_run.add_argument("--pilot-plan", type=Path, default=None)
    p_run.add_argument("--aoi-path", type=Path, default=_default_aoi_path())
    p_run.add_argument(
        "--platform",
        choices=[p.value for p in CloudPlatform],
        default=CloudPlatform.COLAB_FREE.value,
    )

    p_res = sub.add_parser(
        "resume-shard",
        help="Resume one synthetic or controlled real pilot shard from persistent checkpoint",
    )
    p_res.add_argument("--package", default="pkg-04")
    p_res.add_argument("--shard-id", default="pkg-04-s001")
    p_res.add_argument(
        "--mode",
        choices=[m.value for m in ExecutionMode],
        default=ExecutionMode.SYNTHETIC.value,
    )
    p_res.add_argument(
        "--storage-dir",
        type=Path,
        default=REPO_ROOT / ".local" / "cloud_prep" / "synthetic_workspace",
    )
    p_res.add_argument("--user-approved", action="store_true")
    p_res.add_argument("--pilot-plan", type=Path, default=None)
    p_res.add_argument("--aoi-path", type=Path, default=_default_aoi_path())
    p_res.add_argument(
        "--platform",
        choices=[p.value for p in CloudPlatform],
        default=CloudPlatform.COLAB_FREE.value,
    )

    p_val = sub.add_parser(
        "validate-output", help="Validate exported cloud ZIP bundle security & SHA-256"
    )
    p_val.add_argument("--bundle", type=Path, required=True)

    p_exp = sub.add_parser(
        "export-bundle",
        help="Export completed shard outputs into a verified ZIP bundle",
    )
    p_exp.add_argument("--package", default="pkg-04")
    p_exp.add_argument("--shard-id", default="pkg-04-s001")
    p_exp.add_argument(
        "--mode",
        choices=[m.value for m in ExecutionMode],
        default=ExecutionMode.SYNTHETIC.value,
    )
    p_exp.add_argument("--pilot-plan", type=Path, default=None)
    p_exp.add_argument(
        "--storage-dir",
        type=Path,
        default=REPO_ROOT / ".local" / "cloud_prep" / "synthetic_workspace",
    )
    p_exp.add_argument("--output", type=Path, required=True)
    p_exp.add_argument(
        "--platform",
        choices=[p.value for p in CloudPlatform],
        default=CloudPlatform.COLAB_FREE.value,
    )

    p_insp = sub.add_parser(
        "inspect-import", help="Dry-run import inspection of a cloud ZIP bundle"
    )
    p_insp.add_argument("--bundle", type=Path, required=True)
    p_insp.add_argument(
        "--target-dir",
        type=Path,
        default=REPO_ROOT / ".local" / "cloud_prep" / "quarantine_import_target",
    )

    p_imp = sub.add_parser(
        "import-bundle",
        help="Import validated cloud ZIP bundle (dry-run by default; quarantine only for OBSERVED)",
    )
    p_imp.add_argument("--bundle", type=Path, required=True)
    p_imp.add_argument(
        "--target-dir",
        type=Path,
        default=REPO_ROOT / ".local" / "cloud_prep" / "quarantine_import_target",
    )
    p_imp.add_argument(
        "--commit",
        action="store_true",
        help="Commit to isolated target/quarantine directory (never real archive)",
    )

    p_auth = sub.add_parser(
        "auth-preflight",
        help="Explicit live NASA Earthdata authentication preflight (<= 1 MiB diagnostic Range GET)",
    )
    p_auth.add_argument(
        "--pilot-plan",
        type=Path,
        default=REPO_ROOT / "scripts" / "pilot_plans" / "pkg-04-pilot-s001.json",
    )
    p_auth.add_argument("--secret-file", type=Path, default=None)

    sub.add_parser(
        "production-inventory",
        help="Show remaining Phase 4A inventory across all 31 packages without double-counting",
    )
    p_pstat = sub.add_parser(
        "production-status",
        help="Show machine-readable production progress summary from persistent store",
    )
    p_pstat.add_argument(
        "--production-root",
        type=Path,
        default=REPO_ROOT / ".local" / "cloud_prep" / "production_workspace",
    )

    args = parser.parse_args(argv)

    if args.command == "list":
        plan = build_package_plan()
        print(
            json.dumps(
                {
                    "total_packages": len(plan),
                    "packages": [
                        {
                            "package_id": p.package_id,
                            "source_type": p.source_type,
                            "target_items": p.target_items,
                            "estimated_transfer_gib": p.estimated_transfer_gib,
                            "hard_cap_gib": p.hard_cap_gib,
                            "title": p.title,
                        }
                        for p in plan
                    ],
                },
                indent=2,
            )
        )
        return 0

    if args.command == "status":
        real_cp = args.storage_dir / "real_pilot_checkpoint.json"
        if real_cp.is_file():
            data = json.loads(real_cp.read_text(encoding="utf-8"))
            pairs = data.get("pair_records", {})
            print(
                json.dumps(
                    {
                        "storage_dir": str(args.storage_dir),
                        "mode": ExecutionMode.APPROVED_REAL_PILOT.value,
                        "pilot_id": data.get("pilot_id"),
                        "package_id": data.get("package_id"),
                        "completed": sum(
                            1
                            for rec in pairs.values()
                            if rec.get("status") == "COMPLETED"
                        ),
                        "recorded_pairs": len(pairs),
                        "cumulative_transfer_bytes": data.get(
                            "cumulative_transfer_bytes", 0
                        ),
                    },
                    indent=2,
                )
            )
            return 0
        storage = LocalFilesystemAdapter(args.storage_dir)
        store = CloudCheckpointStore(storage)
        entries = store.all_entries()
        print(
            json.dumps(
                {
                    "storage_dir": str(storage.root_dir()),
                    "mode": ExecutionMode.SYNTHETIC.value,
                    "checkpoint_entries": len(entries),
                    "completed": sum(
                        1
                        for e in entries.values()
                        if e.completion_status.value == "COMPLETED"
                    ),
                },
                indent=2,
            )
        )
        return 0

    if args.command == "plan-shard":
        budget = ShardBudget(
            max_granule_pairs=args.max_pairs,
            max_transfer_bytes=int(args.max_gib * (1024**3)),
        )
        shards = plan_package_shards(
            args.package, budget=budget, data_origin=DataOrigin.SYNTHETIC
        )
        print(
            json.dumps(
                {
                    "package_id": args.package,
                    "total_shards": len(shards),
                    "first_shard": shards[0].model_dump(mode="json"),
                    "last_shard": shards[-1].model_dump(mode="json"),
                },
                indent=2,
            )
        )
        return 0

    if args.command == "dry-run":
        if args.pilot_plan is not None:
            rplan = load_real_pilot_plan(args.pilot_plan)
            print(
                json.dumps(
                    {
                        "mode": ExecutionMode.DRY_RUN.value,
                        "pilot_id": rplan.pilot_id,
                        "package_id": rplan.package_id,
                        "pair_count": len(rplan.pairs),
                        "expected_total_transfer_mb": rplan.expected_total_transfer_mb,
                        "budget": rplan.budget.model_dump(mode="json"),
                        "real_external_transfer_bytes": 0,
                        "auto_started_next_shard": False,
                    },
                    indent=2,
                )
            )
            return 0
        shards = plan_package_shards(args.package, data_origin=DataOrigin.SYNTHETIC)
        idx = max(0, min(len(shards) - 1, args.shard_index - 1))
        shard = shards[idx]
        print(
            json.dumps(
                {
                    "mode": ExecutionMode.DRY_RUN.value,
                    "shard": shard.model_dump(mode="json"),
                    "real_external_transfer_bytes": 0,
                    "auto_started_next_shard": False,
                },
                indent=2,
            )
        )
        return 0

    if args.command in {"run-shard", "resume-shard"}:
        mode = ExecutionMode(args.mode)
        if mode == ExecutionMode.APPROVED_REAL_PILOT:
            if args.pilot_plan is None:
                print(
                    json.dumps(
                        {
                            "status": "BLOCKED",
                            "reason": "APPROVED_REAL_PILOT requires --pilot-plan <path> and --user-approved.",
                        },
                        indent=2,
                    )
                )
                return 2
            try:
                rplan = load_real_pilot_plan(args.pilot_plan)
                with tempfile.TemporaryDirectory(
                    prefix="afet360_real_pilot_tmp_"
                ) as td:
                    res = run_real_cloud_pilot(
                        plan=rplan,
                        mode=mode,
                        user_approved=bool(args.user_approved),
                        storage_dir=args.storage_dir,
                        temp_dir=Path(td),
                        aoi_path=args.aoi_path,
                        platform_runtime=CloudPlatform(args.platform),
                    )
            except (RealPilotBlockedError, RealPilotCheckpointError, ValueError) as exc:
                print(json.dumps({"status": "BLOCKED", "reason": str(exc)}, indent=2))
                return 2
            print(json.dumps(res, indent=2))
            return 0

        shard, items = generate_synthetic_cloud_fixture(
            package_id=args.package, shard_id=args.shard_id
        )
        if args.command == "run-shard":
            shard = shard.model_copy(
                update={"budget": ShardBudget(max_granule_pairs=args.max_pairs)}
            )
        storage = LocalFilesystemAdapter(args.storage_dir)
        store = CloudCheckpointStore(storage)
        try:
            with tempfile.TemporaryDirectory(prefix="afet360_cloud_tmp_") as td:
                res = run_cloud_shard(
                    shard=shard,
                    items=items,
                    storage=storage,
                    temp_dir=Path(td),
                    checkpoint_store=store,
                    mode=mode,
                    user_approved=bool(getattr(args, "user_approved", False)),
                )
        except RealCloudAcquisitionBlockedError as exc:
            print(json.dumps({"status": "BLOCKED", "reason": str(exc)}, indent=2))
            return 2
        print(json.dumps(res, indent=2))
        return 0

    if args.command == "export-bundle":
        mode = ExecutionMode(args.mode)
        if mode == ExecutionMode.APPROVED_REAL_PILOT:
            if args.pilot_plan is None:
                print(
                    json.dumps(
                        {
                            "status": "BLOCKED",
                            "reason": "Real pilot export requires --pilot-plan <path>.",
                        },
                        indent=2,
                    )
                )
                return 2
            rplan = load_real_pilot_plan(args.pilot_plan)
            bpath, manifest = export_real_pilot_bundle(
                plan=rplan,
                storage_dir=args.storage_dir,
                output_zip=args.output,
                platform_runtime=CloudPlatform(args.platform),
            )
            print(
                json.dumps(
                    {
                        "bundle_path": str(bpath),
                        "bundle_id": manifest.bundle_id,
                        "data_origin": manifest.data_origin.value,
                        "item_count": manifest.item_count,
                        "size_bytes": bpath.stat().st_size,
                    },
                    indent=2,
                )
            )
            return 0

        shard, _ = generate_synthetic_cloud_fixture(
            package_id=args.package, shard_id=args.shard_id
        )
        storage = LocalFilesystemAdapter(args.storage_dir)
        store = CloudCheckpointStore(storage)
        bpath, manifest = export_shard_bundle(
            shard=shard,
            storage=storage,
            checkpoint_store=store,
            bundle_output_path=args.output,
        )
        print(
            json.dumps(
                {
                    "bundle_path": str(bpath),
                    "bundle_id": manifest.bundle_id,
                    "data_origin": manifest.data_origin.value,
                    "item_count": manifest.item_count,
                    "size_bytes": bpath.stat().st_size,
                },
                indent=2,
            )
        )
        return 0

    if args.command == "validate-output":
        try:
            manifest, _ = validate_and_inspect_bundle_zip(args.bundle)
        except BundleSecurityError as exc:
            print(json.dumps({"status": "REJECTED", "reason": str(exc)}, indent=2))
            return 2
        print(
            json.dumps(
                {
                    "status": "VALID",
                    "bundle_id": manifest.bundle_id,
                    "package_id": manifest.package_id,
                    "shard_id": manifest.shard_id,
                    "data_origin": manifest.data_origin.value,
                    "item_count": manifest.item_count,
                },
                indent=2,
            )
        )
        return 0

    if args.command in {"inspect-import", "import-bundle"}:
        dry = True if args.command == "inspect-import" else (not args.commit)
        try:
            manifest, _ = validate_and_inspect_bundle_zip(args.bundle)
        except BundleSecurityError as exc:
            print(
                json.dumps(
                    {"status": "SECURITY_REJECTED", "reason": str(exc)}, indent=2
                )
            )
            return 2

        if manifest.data_origin == DataOrigin.OBSERVED:
            try:
                qrep = import_real_pilot_to_quarantine(
                    bundle_zip=args.bundle,
                    quarantine_dir=args.target_dir,
                    commit=(not dry),
                )
            except (RealPilotBlockedError, BundleSecurityError) as exc:
                print(json.dumps({"status": "REJECTED", "reason": str(exc)}, indent=2))
                return 2
            print(json.dumps(qrep, indent=2))
            return 0

        report = import_bundle_to_archive(
            bundle_path=args.bundle,
            target_archive_dir=args.target_dir,
            dry_run=dry,
            allow_real_archive=False,
        )
        print(report.model_dump_json(indent=2))
        return (
            0
            if report.status in {"DRY_RUN_VALID", "IMPORTED", "IDEMPOTENT_NOOP"}
            else 2
        )

    if args.command == "auth-preflight":
        plan_obj = load_real_pilot_plan(args.pilot_plan)
        resolved, sec_status = resolve_cloud_secrets(
            ("EARTHDATA_TOKEN",), secret_file=args.secret_file
        )
        preflight = verify_earthdata_authentication(
            plan=plan_obj,
            bearer_token=resolved.get("EARTHDATA_TOKEN"),
        )
        payload = preflight.to_dict()
        payload["secret_source"] = sec_status.sources.get("EARTHDATA_TOKEN", "MISSING")
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0 if preflight.verified else 2

    if args.command == "production-inventory":
        print(
            json.dumps(
                {
                    "remaining_inventory": compute_remaining_inventory(),
                    "source_profiles": SOURCE_EXECUTION_PROFILES,
                },
                indent=2,
                ensure_ascii=False,
            )
        )
        return 0

    if args.command == "production-status":
        prod_store = ProductionDriveStore(args.production_root)
        can_write = not prod_store.has_active_lease()
        ledger = prod_store.load_or_init_ledger(allow_write=can_write)
        summary = prod_store.write_progress_summary(
            ledger,
            session_status="INSPECTED",
            resume_eligible=True,
            allow_write=can_write,
        )
        print(json.dumps(summary, indent=2, ensure_ascii=False))
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
