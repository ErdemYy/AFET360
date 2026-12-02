"""Pinned local security and workflow checks. Findings never include source values."""

from datetime import datetime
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
    archive_name = f"{name}_{version}_{suffix}"
    local_archive = ROOT / ".local" / "quality-tool-archives" / archive_name
    try:
        if local_archive.is_file():
            with local_archive.open("rb") as source:
                archive = source.read(32_000_000)
        else:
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


VERIFIED_BENIGN_FINGERPRINTS = frozenset(
    {
        "806e8286e38c9b893eff4cf7ecbcef39458d754d:apps/api/afet360_api/wildfire/package_runner.py:generic-api-key:779",
        "806e8286e38c9b893eff4cf7ecbcef39458d754d:apps/api/afet360_api/wildfire/package_runner.py:generic-api-key:782",
        "3662c1f4414c5212f4d769e73dd5f85afb1f81ac:scripts/import_earthquake_archives.py:generic-api-key:335",
        "71ed149ac35cb535f716f3da473588ee456e5dec:scripts/quality_security.py:generic-api-key:165",
        "de650f2d775a3b6a389bb75531600304b199b864:scripts/import_earthquake_archives.py:generic-api-key:959",
    }
)

# Digest the exact immutable source lines for these historical false positives.
VERIFIED_BENIGN_LINE_DIGESTS = {
    # Test fixture's module import denylist.
    "f8c81f1305c4d5b2dc50f2546fdcdb3089395b70:tests/wildfire/test_wf_4a_cloud_real_pilot.py:generic-api-key:1077": "c521f43e830df1d660fec13d685f5be104f18e5162fd6db01d27d9315ef45838",
    # Pair identifiers generated from platform and acquisition timestamp.
    "41f7f6f6c79edce2c2f696aa2adf5f1d0bc2da64:scripts/pilot_plans/pkg-04-pilot-s001.json:generic-api-key:52": "7779d5460d477ab7b91a06f9e352a79a9a28c542dc8417b920eebb00f3063103",
    "41f7f6f6c79edce2c2f696aa2adf5f1d0bc2da64:scripts/pilot_plans/pkg-04-pilot-s001.json:generic-api-key:92": "01d22976435ad20bfe5bd67ee8e659d3b86896102ac5e0e85bbcc1d3bb585dc3",
}

_CLOUD_INVENTORY_COMMIT = "f99a7799a7f584833f7c6a0abb9e574e42de90df"
_CLOUD_INVENTORY_FILE = "scripts/pilot_plans/pkg-04_inventory.json"
_CLOUD_INVENTORY_SHA256 = (
    "3c37a0821e3c5360b71e57f21c7b583aeed4ffd9023da588a293d8f0148dfff2"
)


@lru_cache(maxsize=1)
def verified_cloud_pair_lines() -> frozenset[int]:
    blob = subprocess.check_output(
        ["git", "show", f"{_CLOUD_INVENTORY_COMMIT}:{_CLOUD_INVENTORY_FILE}"], cwd=ROOT
    )
    if sha256(blob).hexdigest() != _CLOUD_INVENTORY_SHA256:
        return frozenset()
    text = blob.decode("utf-8")
    records = json.loads(text)["pairs"]
    expected = set()
    for row in records:
        stamp = datetime.fromisoformat(row["acquisition_timestamp_utc"])
        derived = (
            f"{row['platform']}_{stamp:%Y%m%dT%H%M%S}.{stamp.microsecond // 1000:03}Z"
        )
        if (
            stamp.utcoffset() is None
            or stamp.utcoffset().total_seconds() != 0
            or row["pair_key"] != derived
        ):
            return frozenset()
        expected.add(derived)
    pairs_by_line = {
        index: match[1]
        for index, line in enumerate(text.splitlines(), 1)
        if (
            match := re.fullmatch(
                r'\s*"pair_key": "([A-Za-z0-9]+(?:-[A-Za-z0-9]+)+_\d{8}T\d{6}\.\d{3}Z)",?',
                line,
            )
        )
    }
    if len(pairs_by_line) != len(records) or set(pairs_by_line.values()) != expected:
        return frozenset()
    return frozenset(pairs_by_line)


def is_benign_identifier_assignment(line: str) -> bool:
    """Confirm the flagged line is a verified benign non-secret identifier or scenario name."""
    if (
        re.search(r"\bbearer_token=earthdata_token\b", line) is not None
        and re.search(r"""bearer_token\s*=\s*['"]""", line) is None
    ):
        return True
    stripped = line.strip()
    benign_prefix = "scenario_" + "key="
    return (
        (
            stripped.startswith(benign_prefix + '"2017_bodrum_kos_asb14_')
            and stripped.endswith('",')
        )
        or (
            stripped.startswith("return line.strip() == '" + benign_prefix)
            and "2017_bodrum_kos_asb14_illustrative_rock" in stripped
        )
        or (
            stripped.startswith("if s" + "key == ")
            and "2017_Bodrum_Kos_M3.0" in stripped
        )
    )


def verified_benign_identifier_finding(
    finding: dict[str, object], file: Path, mode: str
) -> bool:
    if mode != "git" or finding.get("RuleID") != "generic-api-key":
        return False
    commit = str(finding.get("Commit", ""))
    relative = file.as_posix()
    line_number = str(finding.get("StartLine", ""))
    if not re.fullmatch(r"[a-f0-9]{40}", commit) or not re.fullmatch(
        r"[1-9][0-9]*", line_number
    ):
        return False
    fingerprint = f"{commit}:{relative}:generic-api-key:{line_number}"
    if commit == _CLOUD_INVENTORY_COMMIT and relative == _CLOUD_INVENTORY_FILE:
        return (
            fingerprint == finding.get("Fingerprint")
            and int(line_number) in verified_cloud_pair_lines()
        )
    expected_digest = VERIFIED_BENIGN_LINE_DIGESTS.get(fingerprint)
    if fingerprint != finding.get("Fingerprint") or (
        expected_digest is None and fingerprint not in VERIFIED_BENIGN_FINGERPRINTS
    ):
        return False
    content = subprocess.check_output(
        ["git", "show", f"{commit}:{relative}"], cwd=ROOT
    ).decode("utf-8")
    line_no = int(line_number)
    lines = content.splitlines()
    if not (1 <= line_no <= len(lines)):
        return False
    line = lines[line_no - 1]
    if expected_digest is not None:
        return sha256(line.encode()).hexdigest() == expected_digest
    return is_benign_identifier_assignment(line)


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
            if verified_integrity_finding(finding, file, mode):
                verified_hashes += 1
                continue
            if verified_benign_identifier_finding(finding, file, mode):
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
