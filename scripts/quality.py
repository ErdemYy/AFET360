"""Run the AFET360 quality gates locally or on a disposable CI runner."""

import argparse
from collections.abc import Callable
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
from time import monotonic
from uuid import uuid4
from xml.etree import ElementTree

from .quality_security import Blocked, ROOT, download_tool, secret_scan


# Profiles select each check once. The full suite includes database tests rather than
# rerunning them on top of the backend unit selection.
PROFILES = {
    "Quick": {"standard"},
    "Integration": {"database"},
    "Security": {"security"},
    "Full": {"standard", "database", "build", "security"},
}


class Quality:
    def __init__(self, output: Path, profile: str) -> None:
        self.output = output
        self.profile = profile
        self.results: list[dict[str, object]] = []
        self.env = os.environ.copy()
        managed_node = ROOT / ".tools/node/node-v24.22.3-win-x64"
        if (managed_node / "node.exe").is_file():
            self.env["PATH"] = str(managed_node) + os.pathsep + self.env["PATH"]
        self.env.update(NEXT_TELEMETRY_DISABLED="1", AFET360_QUALITY_BUILD="1")
        self.env.pop("AFET360_RUN_SCIENCE_DB_TESTS", None)
        self.env.pop("AFET360_RUN_OPERATIONS_DB_TESTS", None)
        self.env.pop("AFET360_SYNTHETIC_JOBS", None)
        if sys.platform == "win32" and not self.env.get("AFET360_PLAYWRIGHT_CHANNEL"):
            self.env["AFET360_PLAYWRIGHT_CHANNEL"] = "msedge"

    @staticmethod
    def executable(name: str, path: str | None = None) -> str:
        executable = shutil.which(name, path=path)
        if executable is None:
            raise Blocked(f"{name} is unavailable")
        return executable

    def pnpm(self) -> list[str]:
        if sys.platform != "win32":
            return [self.executable("pnpm")]
        native = Path(self.executable("pnpm.cmd", self.env["PATH"]))
        fallback = (
            native.parent / "../../node/node_modules/pnpm/bin/pnpm.mjs"
        ).resolve()
        if fallback.is_file():
            return [self.executable("node.exe", self.env["PATH"]), str(fallback)]
        return [str(native)]

    def node(self, binary: str) -> list[str]:
        return [
            self.executable("node", self.env["PATH"]),
            str(ROOT / "apps/web/node_modules" / binary),
        ]

    def command(
        self,
        name: str,
        arguments: list[str],
        *,
        extra: dict[str, str] | None = None,
        timeout: int = 180,
        cwd: Path = ROOT,
    ) -> tuple[int, str]:
        log = self.output / (name + ".log")
        result = subprocess.run(
            arguments,
            cwd=cwd,
            env=self.env | (extra or {}),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
        log.write_text(result.stdout + "\n" + result.stderr, encoding="utf-8")
        return result.returncode, result.stdout

    def simple(
        self, name: str, arguments: list[str], **kwargs
    ) -> tuple[int, dict[str, object]]:
        code, _ = self.command(name, arguments, **kwargs)
        return code, {}

    def step(
        self,
        name: str,
        selected: bool,
        check: Callable[[], tuple[int, dict[str, object]]],
    ) -> None:
        if not selected:
            self.results.append(
                {
                    "name": name,
                    "status": "NOT_RUN",
                    "reason": "Outside selected profile",
                }
            )
            return
        print(f"[START] {name}", flush=True)
        started = monotonic()
        code = None
        detail: dict[str, object] = {}
        try:
            code, detail = check()
            status = "PASS" if code == 0 else "FAIL"
        except Blocked as exc:
            status, detail = "BLOCKED", {"reason": str(exc)}
        except FileNotFoundError:
            status, detail = (
                "BLOCKED",
                {"reason": "An executable or prerequisite file was not found"},
            )
        except subprocess.TimeoutExpired:
            status, detail = "FAIL", {"reason": "Check exceeded its configured timeout"}
            code = 124
        except Exception as exc:
            status = "FAIL"
            detail = {"reason": type(exc).__name__}
            code = 1
        duration = round(monotonic() - started, 3)
        self.results.append(
            {
                "name": name,
                "status": status,
                "exit_code": code,
                "duration_seconds": duration,
                **detail,
            }
        )
        print(f"[{status}] {name} ({duration:.3f}s, exit={code})", flush=True)

    def test_result(self, filename: str) -> dict[str, object]:
        path = self.output / filename
        if not path.is_file():
            return {"test_report_available": False}
        xml = ElementTree.parse(path)
        cases = list(xml.iter("testcase"))
        unique = {(item.get("classname"), item.get("name")) for item in cases}
        failures = sum(
            item.find("failure") is not None or item.find("error") is not None
            for item in cases
        )
        skipped = sum(item.find("skipped") is not None for item in cases)
        return {
            "unique": len(unique),
            "executions": len(cases),
            "passed": len(cases) - failures - skipped,
            "failed": failures,
            "skipped": skipped,
        }

    def structured(
        self, name: str, command: list[str], **kwargs
    ) -> tuple[int, dict[str, object]]:
        code, output = self.command(name, command, **kwargs)
        if code:
            return code, {}
        return code, {"evidence": json.loads(output.strip().splitlines()[-1])}

    def audit(self, kind: str, arguments: list[str]) -> tuple[int, dict[str, object]]:
        code, output = self.command(kind, arguments, timeout=120)
        try:
            data = json.loads(output)
            if kind == "uv-audit":
                summary, vulnerabilities = data["summary"], data["vulnerabilities"]
            else:
                summary, vulnerabilities = data["metadata"], data["advisories"]
        except (ValueError, KeyError, TypeError) as exc:
            raise Blocked(
                "The advisory service did not return a usable report"
            ) from exc
        if code not in {0, 1} or (
            code and not vulnerabilities and not data.get("adverse_statuses")
        ):
            raise Blocked("The advisory service did not complete the audit")
        return code, {
            "summary": summary,
            "advisories": vulnerabilities,
            **(
                {"adverse_statuses": data.get("adverse_statuses", [])}
                if kind == "uv-audit"
                else {}
            ),
        }

    def pytest(self, integration: bool) -> tuple[int, dict[str, object]]:
        extra = (
            {
                "AFET360_RUN_OPERATIONS_DB_TESTS": "1",
                "AFET360_RUN_SCIENCE_DB_TESTS": "1",
            }
            if integration
            else {}
        )
        paths = (
            [
                "tests/api",
                "tests/wildfire/test_wf_4b_prep_dataset_foundation.py",
                "tests/wildfire/test_wf_4c_prep_model_training.py",
                "tests/wildfire/test_wf_4d_prep_evaluation.py",
            ]
            if integration
            else [
                "tests/api/test_api.py",
                "tests/api/test_operations.py",
                "tests/api/test_provider_readiness.py",
                "tests/api/test_science_contracts.py",
                "tests/wildfire/test_wf_4b_prep_dataset_foundation.py",
                "tests/wildfire/test_wf_4c_prep_model_training.py",
                "tests/wildfire/test_wf_4d_prep_evaluation.py",
            ]
        )
        code, _ = self.command(
            "pytest",
            [
                sys.executable,
                "-B",
                "-m",
                "pytest",
                "-p",
                "no:cacheprovider",
                "-q",
                "--junitxml=" + str(self.output / "pytest.xml"),
                *paths,
            ],
            extra=extra,
        )
        return code, {
            "tests": self.test_result("pytest.xml"),
            "database_tests": integration,
        }

    def vitest(self) -> tuple[int, dict[str, object]]:
        name = "vitest.xml"
        code, _ = self.command(
            "vitest",
            [
                *self.pnpm(),
                "--filter",
                "@afet360/web",
                "test",
                "--reporter=junit",
                "--outputFile=" + str(self.output / name),
            ],
        )
        return code, {"tests": self.test_result(name)}

    def playwright(self) -> tuple[int, dict[str, object]]:
        from .operations_test_db import isolated_database

        name = "playwright.xml"
        with isolated_database() as (_, _, app):
            code, _ = self.command(
                "playwright",
                [*self.pnpm(), "--filter", "@afet360/web", "test:e2e"],
                extra={
                    "AFET360_E2E_PYTHON": sys.executable,
                    "AFET360_E2E_DATABASE_URL": app.url.render_as_string(
                        hide_password=False
                    ),
                    "AFET360_PLAYWRIGHT_OUTPUT": str(self.output / "browser"),
                    "AFET360_PLAYWRIGHT_JUNIT": str(self.output / name),
                },
                timeout=120,
            )
        detail: dict[str, object] = {"tests": self.test_result(name)}
        report = self.output / name
        if code and report.is_file():
            # Publish source positions only. JUnit failure messages can contain values.
            pattern = re.compile(
                r"\b(?:foundation|workspace)\.spec\.ts:\d{1,4}:\d{1,4}\b"
            )
            xml = ElementTree.parse(report)
            detail["failure_locations"] = sorted(
                {
                    match
                    for kind in ("failure", "error")
                    for element in xml.iter(kind)
                    for match in pattern.findall(element.text or "")
                }
            )
        return code, detail

    def run(self) -> int:
        standard, database, build, security = (
            x in PROFILES[self.profile]
            for x in (
                "standard",
                "database",
                "build",
                "security",
            )
        )
        python = [sys.executable, "-B"]
        web = "@afet360/web"
        tools = self.output / "tools"
        tools.mkdir()

        def python_module(name: str, *args: str) -> list[str]:
            return [*python, "-m", name, *args]

        def lint_workflow() -> tuple[int, dict[str, object]]:
            executable = download_tool("actionlint", tools)
            return self.simple(
                "actionlint", [str(executable), "-no-color", "-shellcheck="]
            )

        def secrets_check() -> tuple[int, dict[str, object]]:
            executable = download_tool("gitleaks", tools)
            code, findings, verified_hashes = secret_scan(executable, self.output)
            return code, {
                "findings": findings,
                "verified_manifest_hashes": verified_hashes,
            }

        self.step(
            "ruff-lint",
            standard,
            lambda: self.simple(
                "ruff-lint",
                python_module(
                    "ruff",
                    "check",
                    "apps/api",
                    "tests/api",
                    "tests/wildfire",
                    "scripts",
                    "infrastructure/alembic",
                ),
            ),
        )
        self.step(
            "ruff-format",
            standard,
            lambda: self.simple(
                "ruff-format",
                python_module(
                    "ruff",
                    "format",
                    "--check",
                    "scripts/quality.py",
                    "scripts/quality_recovery.py",
                    "scripts/quality_security.py",
                    "apps/api/afet360_api/main.py",
                    "tests/api/test_api.py",
                ),
            ),
        )
        self.step(
            "mypy",
            standard,
            lambda: self.simple(
                "mypy",
                python_module(
                    "mypy",
                    "apps/api/afet360_api",
                    "--cache-dir",
                    str(self.output / "mypy"),
                ),
            ),
        )
        self.step("pytest", standard or database, lambda: self.pytest(database))
        self.step(
            "science-generated",
            standard or database,
            lambda: self.simple(
                "science-generated",
                [*python, "scripts/generate_science_contracts.py", "--check"],
            ),
        )
        self.step(
            "uv-lock",
            standard,
            lambda: self.simple(
                "uv-lock",
                [self.executable("uv"), "lock", "--check"],
            ),
        )
        self.step(
            "frontend-lint",
            standard,
            lambda: self.simple(
                "frontend-lint",
                [*self.pnpm(), "--filter", web, "lint"],
            ),
        )
        self.step(
            "frontend-typecheck",
            standard,
            lambda: self.simple(
                "frontend-typecheck",
                [*self.pnpm(), "--filter", web, "typecheck"],
            ),
        )
        self.step(
            "science-ts",
            standard,
            lambda: self.simple(
                "science-ts",
                [
                    *self.node("typescript/bin/tsc"),
                    "--noEmit",
                    "--strict",
                    "tests/contracts/scientific.type-test.ts",
                ],
            ),
        )
        self.step("vitest", standard, self.vitest)
        self.step(
            "isolated-operations",
            database,
            lambda: self.structured(
                "isolated-operations",
                python_module("scripts.operations_smoke"),
            ),
        )
        self.step(
            "migration-drift",
            database,
            lambda: self.simple(
                "migration-drift",
                [*python, "scripts/science_db.py", "check"],
            ),
        )
        self.step(
            "backup-restore",
            database,
            lambda: self.structured(
                "backup-restore",
                python_module("scripts.quality_recovery"),
            ),
        )
        self.step(
            "frontend-build",
            build,
            lambda: self.simple(
                "frontend-build",
                [*self.pnpm(), "--filter", web, "build"],
                timeout=240,
            ),
        )
        build_status = next(
            step["status"] for step in self.results if step["name"] == "frontend-build"
        )

        def browser() -> tuple[int, dict[str, object]]:
            if build_status != "PASS":
                raise Blocked("The isolated production build did not pass")
            return self.playwright()

        self.step("playwright", build, browser)
        self.step("gitleaks", security, secrets_check)
        self.step(
            "uv-audit",
            security,
            lambda: self.audit(
                "uv-audit",
                [self.executable("uv"), "audit", "--locked", "--output-format", "json"],
            ),
        )
        self.step(
            "pnpm-audit",
            security,
            lambda: self.audit(
                "pnpm-audit",
                [*self.pnpm(), "audit", "--json"],
            ),
        )
        self.step("actionlint", security, lint_workflow)

        statuses = [str(result["status"]) for result in self.results]
        summary = {
            name: statuses.count(name)
            for name in ("PASS", "FAIL", "BLOCKED", "NOT_RUN")
        }
        failed_codes = [
            int(result["exit_code"])
            for result in self.results
            if result["status"] == "FAIL" and isinstance(result.get("exit_code"), int)
        ]
        code = (
            (failed_codes[0] or 1) if failed_codes else (2 if summary["BLOCKED"] else 0)
        )
        payload = {
            "profile": self.profile,
            "checks": self.results,
            "counts": summary,
            "exit_code": code,
        }
        (self.output / "results.json").write_text(
            json.dumps(payload, indent=2) + "\n", encoding="utf-8"
        )
        print(
            f"[END] {self.profile} {summary} exit={code}. Output: {self.output.relative_to(ROOT)}",
            flush=True,
        )
        return code


def prepare_ci() -> None:
    """Set up ephemeral fixture credentials in a clean checkout only."""
    local = ROOT / ".local"
    env = ROOT / ".env"
    if not os.environ.get("CI") or env.exists() or (local / "secrets").exists():
        raise ValueError("CI preparation requires a clean checkout and CI environment")
    for path in [env, local / "secrets/db-admin", local / "secrets/db-app"]:
        subprocess.run(
            [
                "git",
                "check-ignore",
                "--no-index",
                "--quiet",
                "--",
                str(path.relative_to(ROOT)),
            ],
            cwd=ROOT,
            check=True,
        )
    secret_dir = local / "secrets"
    secret_dir.mkdir(parents=True)
    admin, app = secrets.token_hex(32), secrets.token_hex(32)
    (secret_dir / "db-admin").write_text(admin, encoding="ascii")
    (secret_dir / "db-app").write_text(app, encoding="ascii")
    with env.open("x", encoding="ascii") as handle:
        handle.write("AFET360_ENV=test\n")
        handle.write(
            "AFET360_DATABASE_URL=postgresql+psycopg://afet360_app:"
            + app
            + "@127.0.0.1:55432/afet360\n"
        )
    print("Disposable CI credentials prepared.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=[*PROFILES, "PrepareCI"])
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    os.chdir(ROOT)
    if args.profile == "PrepareCI":
        prepare_ci()
        return 0
    output = (args.output or ROOT / ".local/quality" / uuid4().hex).resolve()
    base = (ROOT / ".local").resolve()
    if output == base or not output.is_relative_to(base):
        parser.error("--output must be a new directory within .local")
    output.mkdir(parents=True)
    return Quality(output, args.profile).run()


if __name__ == "__main__":
    sys.exit(main())
