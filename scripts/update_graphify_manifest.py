"""Deterministic Graphify scope-manifest generator for AFET360-Earthquake.

Fixes the EQ-3/EQ-4 manifest hash discrepancy where `graphify update .` updated
`graphify-out/manifest.json` and `graph.json` without regenerating
`graphify-out/scope-manifest.json`.
"""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
from hashlib import sha256
import json
from pathlib import Path
import subprocess


FORBIDDEN_PREFIXES = (
    ".local/",
    ".env",
    "secrets/",
)


def compute_scope_manifest(repo_root: Path, *, phase: str) -> dict[str, object]:
    out_dir = repo_root / "graphify-out"
    manifest_path = out_dir / "manifest.json"
    graph_path = out_dir / "graph.json"
    if not manifest_path.is_file() or not graph_path.is_file():
        raise FileNotFoundError(f"Missing graphify-out artifacts in {out_dir}")

    raw_manifest: dict[str, object] = json.loads(manifest_path.read_text(encoding="utf-8"))
    graph_data: dict[str, object] = json.loads(graph_path.read_text(encoding="utf-8"))

    file_hashes: dict[str, str] = {}
    missing_files: list[str] = []
    for rel_path in sorted(raw_manifest.keys()):
        norm = rel_path.replace("\\", "/")
        if any(norm == p or norm.startswith(p) for p in FORBIDDEN_PREFIXES):
            raise ValueError(f"Forbidden sensitive/local path found in Graphify manifest: {norm}")
        abs_path = repo_root / norm
        if abs_path.is_file():
            file_hashes[norm] = sha256(abs_path.read_bytes()).hexdigest()
        else:
            missing_files.append(norm)

    canonical_lines = "\n".join(f"{k}:{v}" for k, v in sorted(file_hashes.items()))
    manifest_sha256 = sha256(canonical_lines.encode("utf-8")).hexdigest()
    graph_json_sha256 = sha256(graph_path.read_bytes()).hexdigest()

    nodes = graph_data.get("nodes", [])
    links = graph_data.get("links", graph_data.get("edges", []))
    communities: set[object] = set()
    if isinstance(nodes, list):
        for n in nodes:
            if isinstance(n, dict) and "community" in n:
                communities.add(n["community"])

    git_head = "UNKNOWN"
    try:
        git_head = subprocess.check_output(
            ["git", "-C", str(repo_root), "rev-parse", "HEAD"],
            text=True,
        ).strip()
    except Exception:
        pass

    scope_manifest: dict[str, object] = {
        "worktree": repo_root.name,
        "phase": phase,
        "generated_at": datetime.now(UTC).isoformat(),
        "git_head": git_head,
        "source_count": len(file_hashes),
        "missing_from_disk_count": len(missing_files),
        "node_count": len(nodes) if isinstance(nodes, list) else 0,
        "edge_count": len(links) if isinstance(links, list) else 0,
        "community_count": len(communities),
        "manifest_sha256": manifest_sha256,
        "graph_json_sha256": graph_json_sha256,
        "files": file_hashes,
    }
    return scope_manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Regenerate graphify-out/scope-manifest.json")
    parser.add_argument("--repo-root", type=Path, default=Path.cwd())
    parser.add_argument("--phase", type=str, required=True)
    args = parser.parse_args()

    repo_root = args.repo_root.resolve()
    scope_manifest = compute_scope_manifest(repo_root, phase=args.phase)
    target = repo_root / "graphify-out" / "scope-manifest.json"
    encoded = (json.dumps(scope_manifest, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    target.write_bytes(encoded)
    file_sha256 = sha256(encoded).hexdigest()
    print(
        json.dumps(
            {
                "phase": scope_manifest["phase"],
                "source_count": scope_manifest["source_count"],
                "node_count": scope_manifest["node_count"],
                "edge_count": scope_manifest["edge_count"],
                "community_count": scope_manifest["community_count"],
                "manifest_sha256": scope_manifest["manifest_sha256"],
                "scope_manifest_file_sha256": file_sha256,
                "graph_json_sha256": scope_manifest["graph_json_sha256"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
