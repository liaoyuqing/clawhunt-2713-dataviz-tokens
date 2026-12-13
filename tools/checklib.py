"""Small helpers shared by the AC checkers (stdlib only)."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECKS = ROOT / "docs" / "checks"
HEX = re.compile(r"^#[0-9A-F]{6}$")


def load_tokens() -> dict:
    return json.loads((ROOT / "tokens" / "tokens.json").read_text(encoding="utf-8"))


def flatten(node: dict, prefix: str = "") -> list[tuple[str, dict]]:
    out: list[tuple[str, dict]] = []
    for key, value in node.items():
        if key.startswith("$") or not isinstance(value, dict):
            continue
        path = f"{prefix}.{key}" if prefix else key
        if "$value" in value:
            out.append((path, value))
        else:
            out.extend(flatten(value, path))
    return out


class Report:
    """Collects check lines and writes them to docs/checks/."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.lines: list[str] = []
        self.failures: list[str] = []

    def check(self, label: str, ok: bool, detail: str) -> bool:
        status = "PASS" if ok else "FAIL"
        self.lines.append(f"{status} {label}: {detail}")
        if not ok:
            self.failures.append(label)
        return ok

    def note(self, text: str) -> None:
        self.lines.append(text)

    def finish(self) -> int:
        CHECKS.mkdir(parents=True, exist_ok=True)
        text = "\n".join(self.lines) + "\n"
        (CHECKS / f"{self.name}.log").write_text(text, encoding="utf-8")
        print(text, end="")
        print(f"{self.name}: {len(self.lines)} lines, {len(self.failures)} failure(s)")
        return 0 if not self.failures else 1
