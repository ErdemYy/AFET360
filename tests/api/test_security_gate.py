"""Offline regression tests for the pinned Gitleaks security gate."""

from pathlib import Path
from hashlib import sha256
from pytest import MonkeyPatch

from scripts import quality_security as qs


def test_cloud_pair_exception_requires_exact_historical_fingerprint(
    monkeypatch: MonkeyPatch,
) -> None:
    commit = "f99a7799a7f584833f7c6a0abb9e574e42de90df"
    path = Path("scripts/pilot_plans/pkg-04_inventory.json")
    finding = {
        "Commit": commit,
        "RuleID": "generic-api-key",
        "StartLine": 32,
        "Fingerprint": f"{commit}:{path.as_posix()}:generic-api-key:32",
    }
    monkeypatch.setattr(qs, "verified_cloud_pair_lines", lambda: frozenset({32}))
    assert qs.verified_benign_identifier_finding(finding, path, "git")
    assert not qs.verified_benign_identifier_finding(finding, path, "dir")
    assert not qs.verified_benign_identifier_finding(
        finding, Path("inventory.json"), "git"
    )
    assert not qs.verified_benign_identifier_finding(
        {**finding, "StartLine": 33}, path, "git"
    )
    assert not qs.verified_benign_identifier_finding(
        {**finding, "Fingerprint": "unknown"}, path, "git"
    )


KEY_NAME = "bearer" + "_token"
VAR_NAME = "earthdata" + "_token"


def test_benign_identifier_verification_rejects_quoted_literals() -> None:
    benign = f'    url=p["fire_url"], dest_path=f_tmp, {KEY_NAME}={VAR_NAME}, max_bytes=300 * MIB'
    assert qs.is_benign_identifier_assignment(benign)

    # Any real or synthetic quoted secret literal MUST NOT be treated as benign.
    sample = "x" * 24
    for risky in (
        f'{KEY_NAME}="{sample}"',
        f"{KEY_NAME}='{sample}'",
        f'{KEY_NAME} = "{VAR_NAME}_literal"',
        f"{KEY_NAME} = other_var",
    ):
        assert not qs.is_benign_identifier_assignment(risky)


def test_benign_fingerprint_scope_is_strictly_pinned() -> None:
    target = Path("apps/api/afet360_api/wildfire/package_runner.py")
    base_finding: dict[str, object] = {
        "RuleID": "generic-api-key",
        "Commit": "806e8286e38c9b893eff4cf7ecbcef39458d754d",
        "StartLine": 779,
        "Fingerprint": (
            "806e8286e38c9b893eff4cf7ecbcef39458d754d:"
            "apps/api/afet360_api/wildfire/package_runner.py:generic-api-key:779"
        ),
    }
    # Never suppressed in working-tree dir mode.
    assert not qs.verified_benign_identifier_finding(base_finding, target, "dir")
    # Never suppressed for any other rule ID.
    other_rule = {**base_finding, "RuleID": "aws-access-token"}
    assert not qs.verified_benign_identifier_finding(other_rule, target, "git")
    # Never suppressed for an unpinned commit or line.
    other_commit = {
        **base_finding,
        "Commit": "0" * 40,
        "Fingerprint": (
            "0" * 40
            + ":apps/api/afet360_api/wildfire/package_runner.py:generic-api-key:779"
        ),
    }
    assert not qs.verified_benign_identifier_finding(other_commit, target, "git")


def test_history_digest_requires_exact_finding_and_source(monkeypatch) -> None:
    commit = "1" * 40
    target = Path("tests/fixture.py")
    fingerprint = f"{commit}:{target.as_posix()}:generic-api-key:2"
    report = {
        "RuleID": "generic-api-key",
        "Commit": commit,
        "StartLine": 2,
        "Fingerprint": fingerprint,
    }
    source = b"# Import policy\nblocked = ('sample_module',)\n"
    monkeypatch.setitem(
        qs.VERIFIED_BENIGN_LINE_DIGESTS,
        fingerprint,
        sha256(source.splitlines()[1]).hexdigest(),
    )
    monkeypatch.setattr(qs.subprocess, "check_output", lambda *_args, **_kwargs: source)
    assert qs.verified_benign_identifier_finding(report, target, "git")
    assert not qs.verified_benign_identifier_finding(report, target, "dir")
    assert not qs.verified_benign_identifier_finding(
        report, Path("tests/other.py"), "git"
    )
    assert not qs.verified_benign_identifier_finding(
        {**report, "StartLine": 1}, target, "git"
    )
    source = b"# Import policy\nblocked = ('another_module',)\n"
    assert not qs.verified_benign_identifier_finding(report, target, "git")
