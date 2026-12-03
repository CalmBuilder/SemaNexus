"""
@Time    : 2026/12/02 14:02
@Author  : zhanglp8181
@File    : test_skill_integrity.py
@Software: PyCharm
SPDX-License-Identifier: Apache-2.0
"""

import json

from dev_tools.check_skill_metadata import SKILLS, validate_skill


def test_all_skills_have_consistent_metadata() -> None:
    paths = [path for path in SKILLS.iterdir() if path.is_dir()]
    assert paths
    issues = [issue for path in paths for issue in validate_skill(path)]
    assert not issues, "\n".join(issues)


def test_validator_detects_a_wrong_contract_and_duplicate_evaluation_id(
    tmp_path,
) -> None:
    skill = tmp_path / "semanexus-example"
    (skill / "assets").mkdir(parents=True)
    (skill / "evals").mkdir()
    (skill / "SKILL.md").write_text(
        "---\nname: semanexus-example\ndescription: Example\n---\n"
    )
    (skill / "skill-card.md").write_text("Example\n")
    (skill / "assets/runtime-contract.yaml").write_text("skill: old-name\n")
    case = {
        "id": "case-1",
        "expected_skill": skill.name,
        "prompt": "Ask",
        "expected_output": "Answer",
        "assertions": ["Verify"],
    }
    (skill / "evals/evals.json").write_text(
        json.dumps({"skill_name": skill.name, "evals": [case, case]})
    )
    issues = validate_skill(skill)
    assert any("runtime contract skill" in issue for issue in issues)
    assert any("duplicate id" in issue for issue in issues)
