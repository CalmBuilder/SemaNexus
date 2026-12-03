"""
@Time    : 2026/12/02 11:57
@Author  : zhanglp8181
@File    : test_project_headers.py
@Software: PyCharm
SPDX-License-Identifier: Apache-2.0
"""

from dev_tools._add_spdx_headers import add_header


def test_python_metadata_preserves_future_import_and_existing_docstring(tmp_path):
    path = tmp_path / "example.py"
    path.write_text(
        '"""Existing module documentation."""\nfrom __future__ import annotations\nx = 1\n'
    )
    assert add_header(path, "2026/12/02 11:57") is True
    result = path.read_text()
    assert "@File    : example.py" in result
    assert "Existing module documentation." in result
    compile(result, str(path), "exec")
    assert add_header(path, "2026/12/02 11:57") is False
    assert path.read_text() == result


def test_shebang_and_future_import_remain_valid(tmp_path):
    path = tmp_path / "script.py"
    path.write_text(
        "#!/usr/bin/env python3\nfrom __future__ import annotations\nx = 1\n"
    )
    assert add_header(path, "2026/12/02 11:57")
    result = path.read_text()
    assert result.startswith('#!/usr/bin/env python3\n"""')
    compile(result, str(path), "exec")


def test_typescript_header_uses_comments(tmp_path):
    path = tmp_path / "component.ts"
    path.write_text("'use client';\n")
    assert add_header(path, "2026/12/02 11:57")
    assert path.read_text().startswith("// @Time")
    assert "// @File    : component.ts" in path.read_text()
