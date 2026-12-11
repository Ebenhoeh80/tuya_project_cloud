"""Static guards that protect Home Assistant's event loop."""

from __future__ import annotations

import ast
from pathlib import Path

COMPONENT = (
    Path(__file__).resolve().parents[1] / "custom_components" / "tuya_project_cloud"
)
BLOCKING_HTTP_PACKAGES = frozenset({"requests", "http.client", "urllib.request"})


def _blocking_findings(path: Path) -> list[str]:
    """Return blocking imports and time.sleep calls found in one module."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    findings: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module:
            names = [node.module]
        elif (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "sleep"
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "time"
        ):
            findings.append(f"{path.name}:{node.lineno} time.sleep")
            continue
        else:
            continue
        for name in names:
            if name.split(".")[0] == "requests" or name in BLOCKING_HTTP_PACKAGES:
                findings.append(f"{path.name}:{node.lineno} import {name}")
    return findings


def test_component_modules_were_found() -> None:
    """The guard must scan real modules, not an empty directory."""
    assert len(list(COMPONENT.glob("*.py"))) > 10


def test_no_blocking_http_or_sleep_in_the_integration() -> None:
    """Blocking HTTP clients or time.sleep would stall Home Assistant's loop.

    Cloud calls go through aiohttp, and paho work runs in the executor.
    """
    findings = [
        finding
        for path in sorted(COMPONENT.glob("*.py"))
        for finding in _blocking_findings(path)
    ]
    assert findings == []
