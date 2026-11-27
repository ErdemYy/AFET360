"""Offline regression tests for the pinned Gitleaks security gate."""

from pathlib import Path

from scripts import quality_security as qs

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
