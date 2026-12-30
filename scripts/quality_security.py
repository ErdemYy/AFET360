"""Pinned local security and workflow checks. Findings never include source values."""

from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from urllib.request import urlopen
import zipfile


ROOT = Path(__file__).resolve().parents[1]
RELEASES = {
    "actionlint": (
        "rhysd/actionlint",
        "1.7.11",
        {
            "win32": (
                "windows_amd64.zip",
                "5414b7124a91f4b5abee62e5c9d84802237734f8d15b9b7032732a32c3ebffa3",
            ),
            "linux": (
                "linux_amd64.tar.gz",
                "900919a84f2229bac68ca9cd4103ea297abc35e9689ebb842c6e34a3d1b01b0a",
            ),
        },
    ),
    "gitleaks": (
        "gitleaks/gitleaks",
        "8.30.0",
        {
            "win32": (
                "windows_x64.zip",
                "54fe94f644b832dd08e8c3a5915efb3bfa862386d59fb27ca0792cb687a83573",
            ),
            "linux": (
                "linux_x64.tar.gz",
                "79a3ab579b53f71efd634f3aaf7e04a0fa0cf206b7ed434638d1547a2470a66e",
            ),
        },
    ),
}


class Blocked(RuntimeError):
    """A quality check could not run because a prerequisite was unavailable."""


def download_tool(name: str, destination: Path) -> Path:
    if platform.machine().lower() not in {"amd64", "x86_64"}:
        raise Blocked("Pinned workflow and security tools require x64")
    repository, version, assets = RELEASES[name]
    if sys.platform not in assets:
        raise Blocked("No pinned tool artifact for this platform")
    suffix, digest = assets[sys.platform]
    url = f"https://github.com/{repository}/releases/download/v{version}/{name}_{version}_{suffix}"
    try:
        with urlopen(url, timeout=25) as response:
            archive = response.read(32_000_000)
    except OSError as exc:
        raise Blocked("Pinned tool release is unavailable") from exc
    if sha256(archive).hexdigest() != digest:
        raise RuntimeError("Pinned tool release checksum failed")
    windows = sys.platform == "win32"
    member = name + (".exe" if windows else "")
    if windows:
        with zipfile.ZipFile(BytesIO(archive)) as package:
            executable = package.read(member)
    else:
        with tarfile.open(fileobj=BytesIO(archive), mode="r:gz") as package:
            stream = package.extractfile(member)
            if stream is None:
                raise RuntimeError("Pinned executable missing")
            executable = stream.read()
    path = destination / member
    path.write_bytes(executable)
    path.chmod(0o700)
    return path


def git_paths() -> set[str]:
    result = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT,
    )
    return set(result.decode().split("\0")) - {""}


@lru_cache
def source_digests(path: str) -> set[str]:
    original = ROOT / path
    if not original.is_file() or not original.resolve().is_relative_to(ROOT):
        return set()
    blobs = [original.read_bytes()]
    commits = subprocess.check_output(
        ["git", "log", "--all", "--format=%H", "--", path], cwd=ROOT
    )
    for commit in commits.decode().splitlines():
        result = subprocess.run(
            ["git", "show", f"{commit}:{path}"],
            cwd=ROOT,
            capture_output=True,
            check=False,
        )
        if result.returncode == 0:
            blobs.append(result.stdout)
    digests = set()
    for blob in blobs:
        lf = blob.replace(b"\r\n", b"\n")
        digests.update(
            sha256(value).hexdigest()
            for value in (blob, lf, lf.replace(b"\n", b"\r\n"))
        )
    return digests


def _read_finding_line(finding: dict[str, object], file: Path, mode: str) -> str | None:
    relative = file.as_posix()
    if mode == "git":
        commit = str(finding["Commit"])
        if not re.fullmatch(r"[a-f0-9]{40}", commit):
            return None
        res = subprocess.run(
            ["git", "show", f"{commit}:{relative}"],
            cwd=ROOT,
            capture_output=True,
            check=False,
        )
        if res.returncode != 0:
            return None
        content = res.stdout.decode("utf-8", errors="replace")
    else:
        content = (ROOT / file).read_text(encoding="utf-8", errors="replace")
    lines = content.splitlines()
    idx = int(str(finding["StartLine"])) - 1
    return lines[idx] if 0 <= idx < len(lines) else None


def verified_false_positive_finding(
    finding: dict[str, object], file: Path, mode: str
) -> bool:
    """Verify exact, content-checked gitleaks false positives without broad allowlists."""
    if finding.get("RuleID") != "generic-api-key":
        return False
    relative = file.as_posix()
    line = _read_finding_line(finding, file, mode)
    if line is None:
        return False
    stripped = line.strip()
    if relative == "apps/api/afet360_api/wildfire/package_runner.py":
        return bool(
            re.fullmatch(
                r'url=p\["(?:fire_url|geo_url)"\],\s*dest_path=[fg]_tmp,\s*bearer_token=earthdata_token,\s*max_bytes=300 \* MIB',
                stripped,
            )
        )
    if mode == "git" and relative in {
        "scripts/pilot_plans/pkg-04_inventory.json",
        "scripts/pilot_plans/pkg-04-pilot-s001.json",
    }:
        return bool(
            re.fullmatch(
                r'"pair_key":\s*"(?:Suomi-NPP|NOAA-20|NOAA-21)_\d{8}T\d{6}\.000Z",?',
                stripped,
            )
        )
    if mode == "git" and relative == "scripts/import_earthquake_archives.py":
        return sha256(stripped.encode("utf-8")).hexdigest() in {
            "406f5813c7f3ebb085fb61eb6db356cdcc3e6fa93667b34b188483ecc0b69065",
            "18f47d24cbc3754ad8e62c3225a6c4309c6cb4422a5980ef9310bb20693ffd63",
            "2bd7255c409b97148e75f6c0157627b643909c8fde2b8d42c25aad34b1260443",
        }
    if mode == "git" and relative == "scripts/quality_security.py":
        return sha256(stripped.encode("utf-8")).hexdigest() in {
            "b6ec87c55e0678824006d5bb88c4532c4e24e51a0dc0486a0f9ac1f578404580",
            "c125be95cf0fa907044dd02ce97e2b8d81f2df3faaa8765d6a7bf3873514d469",
        }
    if mode == "git" and relative == "tests/wildfire/test_wf_4a_cloud_real_pilot.py":
        return (
            sha256(stripped.encode("utf-8")).hexdigest()
            == "c521f43e830df1d660fec13d685f5be104f18e5162fd6db01d27d9315ef45838"
        )
    if mode == "git" and relative == "tests/wildfire/test_wf_archive_dataset.py":
        return sha256(stripped.encode("utf-8")).hexdigest() in {
            "823aeb663d733b1312b7b906413c5c3e98df58f71a2111a66210806aaccf449b",
            "fa956f489060e0deb45316197819406eaafd8dceedf7800370b9456555deebb0",
        }
    if mode == "git" and relative == "tests/landslide/test_ls0_foundation.py":
        return (
            sha256(stripped.encode("utf-8")).hexdigest()
            == "f5470a0637cb03d027e3b3e74df8ded9beec81aeb937485a146e944535a31e49"
        )
    if mode == "git" and relative == "apps/api/afet360_api/flood/routes.py":
        return bool(re.fullmatch(r'"layer_key":\s*"hydrobasins_l[68]",?', stripped))
    if relative == "scripts/avalanche_av2_acquire_sources.py":
        return sha256(stripped.encode("utf-8")).hexdigest() in {
            "76ac15d2d505559d0ad743110a8a7406ee4c2ff206a502a6b998e98fba4ba9c2",
            "a78d710c9971dd644961ae778aad608b1f227a3b381ca3ecb9e6a2ebd4e1370a",
            "adc504d6dbf88617e00dfc54ea5794de6ed0ab0068e52c5bc71d0bf5b9ac6bb4",
            "8da099cc6bc3af5f0452dde55c61d0b41005d8ab8fcaa3e3742c34a37196c7f2",
            "484fcba1a4af8b7ac9270ebec0ca1dbdaffbc754696d1adc27a1ea1696b5740c",
            "f746262bd74d4f048674ca4ab7f890409af1814e00c464fa2519bc7236e252ad",
            "e986658537ece99377ed27266a09e0430e2a26580ac98827dcbbb4921fd79e8e",
            "edb2b0862d3471207f78a9b7989539550094dc7555ed4687f886e86576dd3276",
            "e5d30d9e900a7ffd15d266abd4af1acd84db8beeeb7a6298bd54422157655d35",
            "5604b400b1c2f04ca57ae24ba48fb12ec83e49cba39510168c0495d1be6aec2a",
        }
    if relative == "scripts/avalanche_av2_pipeline.py":
        return (
            sha256(stripped.encode("utf-8")).hexdigest()
            == "bb5263c34175421f8bee1fa6a2ad329ed03c21da951300b199f21477ed99863f"
        )
    if (
        mode == "git"
        and relative
        == "docs/reports/DROUGHT_5_EVAPORATIVE_STRESS_FEASIBILITY_REPORT.md"
    ):
        return (
            sha256(stripped.encode("utf-8")).hexdigest()
            == "47066f06b8b09b11f001ee087fa91c5b6aeac24563f354648b17e81ff19b0215"
        )
    if mode == "git" and relative == "scripts/drought_dr8r_recomputation.py":
        return sha256(stripped.encode("utf-8")).hexdigest() in {
            "c9d441d474e723d6aa0911df375335a64a53514b99a001831c862eda25e0a57c",
            "e179dc45e40860f3b969224734044c866a4988298fe5f38de37de95f680e8c9d",
            "1db46e10b52bdd15e9a52ec2fbeb4b3e0b16ff019f01419a3cc4871bd864cea3",
            "13e4607e3d84b50af4cc12bc59b5241121cd39fb826018dd7219a63e658d2740",
            "9a19b806c4208074ec066ec08b77ad5350c40f21ee819da75d2ffb67ce4be8d5",
            "877d76e3d7c4dfb88a7993ebde9f60ff6689bf829eb31ed444dbc3492e36ee56",
        }
    if mode == "git" and relative == "scripts/model02_build_eq_package.py":
        return sha256(stripped.encode("utf-8")).hexdigest() in {
            "2cd024cc16b3a93db9550b7dcf2dd6d6127a1232cba41c2f69d8195fc80cdc55",
            "eed97bbd5115ff7cc75ac6625575e501735c71ee37ec40cedf46e5a9aec46257",
            "ce89f8c0a7830f4cc812b6b50be3dacda2d45ca48914f3fc5a86a4504d0e2fe1",
            "c0b5bbaed9415b23cb1709b22e3dd44937b96cf73336c4031a7beb1ae6b647ab",
            "e57a082780f816945ce2b1f1d0ffcab6acd12999be955e228d907ec052ba0840",
            "35f1571a2f8bba563ad395c9c23b1604881902f4a2f7a2c32b1a0f3723a5b638",
        }
    return False


def verified_integrity_finding(
    finding: dict[str, object], file: Path, mode: str
) -> bool:
    relative = file.as_posix()
    if finding["RuleID"] != "generic-api-key" or not re.fullmatch(
        r"docs/qa/(?:phase-1(?:a-r|b|c|d)|phase-2a)/file-integrity-manifest\.json",
        relative,
    ):
        return False
    if mode == "git":
        commit = str(finding["Commit"])
        if not re.fullmatch(r"[a-f0-9]{40}", commit):
            return False
        content = subprocess.check_output(
            ["git", "show", f"{commit}:{relative}"], cwd=ROOT
        ).decode()
    else:
        content = (ROOT / file).read_text(encoding="utf-8")
    if json.loads(content).get("algorithm") != "SHA-256":
        return False
    line = content.splitlines()[int(str(finding["StartLine"])) - 1]
    pair = re.fullmatch(r'\s*"([a-zA-Z0-9_.\-/]+)": "([0-9a-f]{64})",?\s*', line)
    return bool(pair and pair[2] in source_digests(pair[1]))


def secret_scan(
    executable: Path, work: Path
) -> tuple[int, list[dict[str, object]], int]:
    with TemporaryDirectory(prefix="secret-scan-", dir=work) as directory:
        return _scan(executable, work, Path(directory))


def _scan(
    executable: Path, work: Path, snapshot: Path
) -> tuple[int, list[dict[str, object]], int]:
    paths = git_paths()
    known = []
    for file in (ROOT / ".local/secrets").glob("*"):
        if file.is_file():
            value = file.read_bytes().strip()
            if len(value) >= 16:
                known.append(value)
    env = ROOT / ".env"
    if env.is_file():
        for line in env.read_bytes().splitlines():
            name, _, value = line.partition(b"=")
            if any(
                word in name.upper()
                for word in (b"KEY", b"PASSWORD", b"TOKEN", b"DATABASE_URL", b"SECRET")
            ):
                value = value.strip().strip(b"\"'")
                if len(value) >= 16:
                    known.append(value)
    findings = []
    verified_hashes = 0
    for relative in sorted(paths):
        original = ROOT / relative
        if (
            not original.is_file()
            or original.is_symlink()
            or not original.resolve().is_relative_to(ROOT)
        ):
            continue
        if original.stat().st_size > 5_000_000:
            raise Blocked("Visible file exceeds scoped secret scan size limit")
        if any(value in original.read_bytes() for value in known):
            findings.append({"file": relative, "rule": "match-local-credential"})
        copy = snapshot / relative
        copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(original, copy)

    for mode, source in (("git", ROOT), ("dir", snapshot)):
        report = work / f"gitleaks-{mode}.json"
        command = [
            str(executable),
            mode,
            "--redact=100",
            "--no-banner",
            "--exit-code=10",
            f"--report-path={report}",
            "--report-format=json",
            str(source),
        ]
        if mode == "git":
            command.insert(2, "--log-opts=--all")
        result = subprocess.run(
            command, cwd=ROOT, capture_output=True, timeout=100, check=False
        )
        if result.returncode not in {0, 10} or not report.is_file():
            raise Blocked("Gitleaks did not return a complete report")
        for finding in json.loads(report.read_text(encoding="utf-8")) or []:
            file = Path(finding["File"])
            if file.is_absolute():
                file = file.relative_to(source)
            if verified_integrity_finding(
                finding, file, mode
            ) or verified_false_positive_finding(finding, file, mode):
                verified_hashes += 1
                continue
            findings.append(
                {
                    "mode": mode,
                    "file": file.as_posix(),
                    "line": finding["StartLine"],
                    "rule": finding["RuleID"],
                }
            )
    return int(bool(findings)), findings, verified_hashes
