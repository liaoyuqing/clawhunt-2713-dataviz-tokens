"""Run every AC checker and write a single summary log."""

from __future__ import annotations

import contextlib
import importlib
import io
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))

MODULES = [
    "check_ac1_tokens",
    "check_ac2_dei",
    "check_ac3_cvd",
    "check_ac4_contrast",
    "check_ac5_modes",
]


def main() -> int:
    lines = ["# check-all summary", ""]
    failures = 0
    for name in MODULES:
        module = importlib.import_module(name)
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = module.main()
        failures += 0 if code == 0 else 1
        output = buffer.getvalue().strip().splitlines()
        checks = [line for line in output if line.startswith(("PASS", "FAIL"))]
        passed = sum(1 for line in checks if line.startswith("PASS"))
        lines.append(f"{name}: exit={code} checks={len(checks)} pass={passed} fail={len(checks) - passed}")
        for line in checks:
            if line.startswith("FAIL"):
                lines.append("  " + line)
    lines.append("")
    lines.append(f"TOTAL modules={len(MODULES)} failed_modules={failures}")
    text = "\n".join(lines) + "\n"
    (ROOT / "docs" / "checks").mkdir(parents=True, exist_ok=True)
    (ROOT / "docs" / "checks" / "summary.log").write_text(text, encoding="utf-8")
    print(text, end="")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
