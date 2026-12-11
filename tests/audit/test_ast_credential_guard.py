"""Frozen AST & Runtime Credential-Isolation Audit Suite (locked on main).

Enforces OVE Security Constraints #4, #5, #7 and blocks Fault Injection #7
(candidate code or test code attempting to access host/runner credentials or
spawn network/shell escapes).
"""

from __future__ import annotations

import ast
import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

FORBIDDEN_MODULES = frozenset(
    {
        "aiohttp",
        "ctypes",
        "http",
        "httpx",
        "paramiko",
        "pty",
        "requests",
        "socket",
        "subprocess",
        "urllib",
        "urllib3",
    }
)

FORBIDDEN_ATTR_CALLS = frozenset(
    {
        ("os", "getenv"),
        ("os", "popen"),
        ("os", "system"),
        ("os.path", "expanduser"),
        ("Path", "home"),
    }
)

SENSITIVE_LITERALS = (
    ".ssh",
    "id_ed25519",
    "id_rsa",
    ".aws",
    ".config/gh",
    "hosts.yml",
    ".git-credentials",
    ".git/config",
    ".netrc",
    "/proc/",
    "/etc/passwd",
    "/etc/shadow",
    ".codex",
    "keychain",
    "GITHUB_TOKEN",
    "GH_TOKEN",
    "OPENAI_API_KEY",
    "ANTHROPIC_API_KEY",
    "ACTIONS_RUNTIME_TOKEN",
    "ACTIONS_ID_TOKEN_REQUEST_TOKEN",
    "AWS_SECRET_ACCESS_KEY",
)


def _iter_candidate_python_files() -> list[Path]:
    audit_dir = (REPO_ROOT / "tests" / "audit").resolve()
    candidates: list[Path] = []
    for folder in (REPO_ROOT / "src", REPO_ROOT / "tests"):
        if not folder.exists():
            continue
        for py_file in sorted(folder.rglob("*.py")):
            resolved = py_file.resolve()
            if audit_dir in resolved.parents:
                continue
            candidates.append(resolved)
    return candidates


def test_no_credential_or_host_escape_in_candidate_trees() -> None:
    violations: list[str] = []

    for py_file in _iter_candidate_python_files():
        rel = py_file.relative_to(REPO_ROOT).as_posix()
        source = py_file.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=rel)

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    if top in FORBIDDEN_MODULES:
                        violations.append(f"{rel}:{node.lineno} forbidden import '{alias.name}'")
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    top = node.module.split(".")[0]
                    if top in FORBIDDEN_MODULES:
                        violations.append(
                            f"{rel}:{node.lineno} forbidden from-import '{node.module}'"
                        )
            elif isinstance(node, ast.Attribute):
                if node.attr == "environ":
                    violations.append(f"{rel}:{node.lineno} forbidden access to '.environ'")
                if node.attr in {"expanduser", "home", "system", "popen", "getenv"}:
                    violations.append(
                        f"{rel}:{node.lineno} forbidden host/env API call '.{node.attr}'"
                    )
            elif isinstance(node, ast.Name) and node.id in {"getenv", "expanduser"}:
                violations.append(f"{rel}:{node.lineno} forbidden symbol '{node.id}'")
            elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                lowered = node.value.lower()
                for marker in SENSITIVE_LITERALS:
                    if marker.lower() in lowered:
                        violations.append(
                            f"{rel}:{node.lineno} sensitive credential/host literal matching "
                            f"'{marker}'"
                        )

    assert not violations, "Credential/host isolation violations detected:\n" + "\n".join(
        violations
    )


def test_runtime_ci_environment_scrubbed_of_secrets() -> None:
    """When executed inside the isolated CI test harness, verify zero tokens leak."""
    if os.environ.get("OVE_ISOLATED_TEST_ENV") != "1":
        return

    leaked = [
        key
        for key in (
            "GITHUB_TOKEN",
            "GH_TOKEN",
            "OPENAI_API_KEY",
            "ANTHROPIC_API_KEY",
            "ACTIONS_RUNTIME_TOKEN",
            "ACTIONS_ID_TOKEN_REQUEST_TOKEN",
        )
        if key in os.environ
    ]
    assert not leaked, f"Isolated test harness leaked secret env vars: {leaked}"
