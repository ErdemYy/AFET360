"""Portable AFET360 Cloud Acquisition CLI (`scripts/wildfire_cloud_acquire.py`).

Platform-independent (Linux / Colab / Kaggle / Windows).
Default execution mode is DRY_RUN / SYNTHETIC.
Real external bulk acquisition is BLOCKED without explicit user approval and pilot budgets.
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
    ExecutionMode,
    ShardBudget,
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
    validate_and_inspect_bundle_zip,
)
from afet360_api.wildfire.package_runner import build_package_plan  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="AFET360 WF-4A-CLOUD-PREP Portable Cloud Acquisition CLI"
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

    p_plan = sub.add_parser(
        "plan-shard", help="Show versioned shard breakdown for a package"
    )
    p_plan.add_argument("--package", default="pkg-04")
    p_plan.add_argument("--max-pairs", type=int, default=10)
    p_plan.add_argument("--max-gib", type=float, default=1.0)

    p_run = sub.add_parser(
        "run-shard", help="Run one shard (default SYNTHETIC; real blocked)"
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

    p_res = sub.add_parser(
        "resume-shard", help="Resume one synthetic shard from persistent checkpoint"
    )
    p_res.add_argument("--package", default="pkg-04")
    p_res.add_argument("--shard-id", default="pkg-04-s001")
    p_res.add_argument(
        "--storage-dir",
        type=Path,
        default=REPO_ROOT / ".local" / "cloud_prep" / "synthetic_workspace",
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
        "--storage-dir",
        type=Path,
        default=REPO_ROOT / ".local" / "cloud_prep" / "synthetic_workspace",
    )
    p_exp.add_argument("--output", type=Path, required=True)

    p_insp = sub.add_parser(
        "inspect-import", help="Dry-run import inspection of a cloud ZIP bundle"
    )
    p_insp.add_argument("--bundle", type=Path, required=True)
    p_insp.add_argument(
        "--target-dir",
        type=Path,
        default=REPO_ROOT / ".local" / "cloud_prep" / "synthetic_import_target",
    )

    p_imp = sub.add_parser(
        "import-bundle", help="Import validated cloud ZIP bundle (dry-run by default)"
    )
    p_imp.add_argument("--bundle", type=Path, required=True)
    p_imp.add_argument(
        "--target-dir",
        type=Path,
        default=REPO_ROOT / ".local" / "cloud_prep" / "synthetic_import_target",
    )
    p_imp.add_argument(
        "--commit", action="store_true", help="Commit to isolated synthetic target dir"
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
        storage = LocalFilesystemAdapter(args.storage_dir)
        store = CloudCheckpointStore(storage)
        entries = store.all_entries()
        print(
            json.dumps(
                {
                    "storage_dir": str(storage.root_dir()),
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
        mode = (
            ExecutionMode(args.mode)
            if args.command == "run-shard"
            else ExecutionMode.SYNTHETIC
        )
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
                    "item_count": manifest.item_count,
                },
                indent=2,
            )
        )
        return 0

    if args.command in {"inspect-import", "import-bundle"}:
        dry = True if args.command == "inspect-import" else (not args.commit)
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

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
