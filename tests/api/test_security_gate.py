"""Offline regression tests for the pinned Gitleaks security gate."""

from __future__ import annotations

from pathlib import Path

from pytest import MonkeyPatch

from scripts import quality_security as qs

KEY_NAME = "bearer" + "_token"
VAR_NAME = "earthdata" + "_token"


def test_cloud_pair_exception_requires_exact_git_path_and_pattern(
    monkeypatch: MonkeyPatch,
) -> None:
    commit = "f99a7799a7f584833f7c6a0abb9e574e42de90df"
    path = Path("scripts/pilot_plans/pkg-04_inventory.json")
    finding: dict[str, object] = {
        "Commit": commit,
        "RuleID": "generic-api-key",
        "StartLine": 32,
    }
    valid_line = '  "pair_key": "NOAA-20_20220622T010000.000Z",'
    monkeypatch.setattr(qs, "_read_finding_line", lambda *_args, **_kwargs: valid_line)

    assert qs.verified_false_positive_finding(finding, path, "git")
    assert not qs.verified_false_positive_finding(finding, path, "dir")
    assert not qs.verified_false_positive_finding(
        finding, Path("inventory.json"), "git"
    )

    # Non-matching line must be rejected
    monkeypatch.setattr(
        qs, "_read_finding_line", lambda *_args, **_kwargs: '"api_key": "secret123456"'
    )
    assert not qs.verified_false_positive_finding(finding, path, "git")


def test_benign_identifier_verification_rejects_quoted_literals(
    monkeypatch: MonkeyPatch,
) -> None:
    target = Path("apps/api/afet360_api/wildfire/package_runner.py")
    finding: dict[str, object] = {
        "Commit": "806e8286e38c9b893eff4cf7ecbcef39458d754d",
        "RuleID": "generic-api-key",
        "StartLine": 779,
    }
    benign = f'url=p["fire_url"], dest_path=f_tmp, {KEY_NAME}={VAR_NAME}, max_bytes=300 * MIB'
    monkeypatch.setattr(qs, "_read_finding_line", lambda *_args, **_kwargs: benign)
    assert qs.verified_false_positive_finding(finding, target, "git")

    # Any real or synthetic quoted secret literal MUST NOT be treated as benign.
    sample = "x" * 24
    for risky in (
        f'{KEY_NAME}="{sample}"',
        f"{KEY_NAME}='{sample}'",
        f'{KEY_NAME} = "{VAR_NAME}_literal"',
        f"{KEY_NAME} = other_var",
    ):
        monkeypatch.setattr(qs, "_read_finding_line", lambda *_a, _r=risky, **_k: _r)
        assert not qs.verified_false_positive_finding(finding, target, "git")


def test_benign_finding_rejects_other_rules_and_unlisted_files(
    monkeypatch: MonkeyPatch,
) -> None:
    target = Path("apps/api/afet360_api/wildfire/package_runner.py")
    base_finding: dict[str, object] = {
        "RuleID": "generic-api-key",
        "Commit": "806e8286e38c9b893eff4cf7ecbcef39458d754d",
        "StartLine": 779,
    }
    benign = f'url=p["fire_url"], dest_path=f_tmp, {KEY_NAME}={VAR_NAME}, max_bytes=300 * MIB'
    monkeypatch.setattr(qs, "_read_finding_line", lambda *_args, **_kwargs: benign)

    # Never suppressed for any other rule ID.
    other_rule = {**base_finding, "RuleID": "aws-access-token"}
    assert not qs.verified_false_positive_finding(other_rule, target, "git")

    # Never suppressed for an unlisted file path.
    assert not qs.verified_false_positive_finding(
        base_finding, Path("apps/api/afet360_api/other.py"), "git"
    )
