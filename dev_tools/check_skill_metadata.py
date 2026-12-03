"""
 @Time    : 2026/12/02 14:02
 @Author  : zhanglp8181
 @File    : check_skill_metadata.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

Validate local skill names, required files and evaluation case structure.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"


def validate_skill(path: Path) -> list[str]:
    """Return concrete problems for one skill without executing evaluation cases."""
    issues: list[str] = []
    for rel in (
        "SKILL.md",
        "skill-card.md",
        "assets/runtime-contract.yaml",
        "evals/evals.json",
    ):
        if not (path / rel).is_file():
            issues.append(f"{path.name}: missing {rel}")
    skill = path / "SKILL.md"
    if skill.is_file():
        content = skill.read_text(encoding="utf-8")
        parts = content.split("---", 2)
        if len(parts) < 3 or parts[0].strip():
            issues.append(f"{path.name}: invalid SKILL.md frontmatter")
        else:
            found = re.search(r"(?m)^name:\s*([a-z0-9-]+)\s*$", parts[1])
            if not found or found.group(1) != path.name:
                issues.append(f"{path.name}: frontmatter name must match directory")
            if not re.search(r"(?m)^description:\s*\S", parts[1]):
                issues.append(f"{path.name}: missing description")
    contract = path / "assets/runtime-contract.yaml"
    if contract.is_file():
        found = re.search(r"(?m)^skill:\s*([a-z0-9-]+)\s*$", contract.read_text())
        if not found or found.group(1) != path.name:
            issues.append(f"{path.name}: runtime contract skill must match directory")
    evals = path / "evals/evals.json"
    if evals.is_file():
        try:
            data = json.loads(evals.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as exc:
            issues.append(f"{path.name}: invalid evaluation JSON: {exc}")
            return issues
        if not isinstance(data, dict) or data.get("skill_name") != path.name:
            issues.append(f"{path.name}: evaluation skill_name must match directory")
            return issues
        cases = data.get("evals")
        if not isinstance(cases, list) or not cases:
            issues.append(f"{path.name}: evaluation cases must be a non-empty list")
            return issues
        ids: set[str] = set()
        for i, case in enumerate(cases, 1):
            if not isinstance(case, dict):
                issues.append(f"{path.name}: evaluation case {i} is not an object")
                continue
            identity = case.get("id")
            if not isinstance(identity, str) or not identity or identity in ids:
                issues.append(
                    f"{path.name}: evaluation case {i} has a missing or duplicate id"
                )
            else:
                ids.add(identity)
            if case.get("expected_skill") != path.name:
                issues.append(
                    f"{path.name}: evaluation case {i} has the wrong expected_skill"
                )
            if not isinstance(case.get("prompt"), str) or not case["prompt"].strip():
                issues.append(f"{path.name}: evaluation case {i} has no prompt")
            if (
                not isinstance(case.get("expected_output"), str)
                or not case["expected_output"].strip()
            ):
                issues.append(
                    f"{path.name}: evaluation case {i} has no expected output"
                )
            assertions = case.get("assertions")
            if (
                not isinstance(assertions, list)
                or not assertions
                or not all(
                    isinstance(item, str) and item.strip() for item in assertions
                )
            ):
                issues.append(
                    f"{path.name}: evaluation case {i} needs non-empty assertions"
                )
    return issues


def main() -> int:
    paths = sorted(p for p in SKILLS.iterdir() if p.is_dir())
    issues = [item for path in paths for item in validate_skill(path)]
    for item in issues:
        print(item)
    print(f"{len(issues)} metadata issue(s) across {len(paths)} skills")
    return int(bool(issues) or not paths)


if __name__ == "__main__":
    raise SystemExit(main())
