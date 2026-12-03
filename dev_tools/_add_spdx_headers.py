"""
 @Time    : 2026/12/02 11:57
 @Author  : zhanglp8181
 @File    : _add_spdx_headers.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

Add the project's author metadata and Apache license identifier to selected files.
Existing headers are left untouched. Pass explicit first-party Python or
JavaScript/TypeScript paths; signed skills and vendored material are excluded.
"""

from __future__ import annotations

import argparse
import ast
import datetime
import io
import re
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXCLUDED = {"skills", "vendor", "pros", "changelogs", "node_modules", ".venv"}


def add_header(path: Path, timestamp: str) -> bool:
    """Add a header without changing Python's executable syntax tree."""
    source = path.read_text(encoding="utf-8")
    if "SPDX-License-Identifier" in source[:2000]:
        return False
    lines = [
        f"@Time    : {timestamp}",
        "@Author  : zhanglp8181",
        f"@File    : {path.name}",
        "@Software: PyCharm",
        "SPDX-License-Identifier: Apache-2.0",
    ]
    if path.suffix == ".py":
        before = ast.parse(source)
        has_doc = bool(
            before.body
            and isinstance(before.body[0], ast.Expr)
            and isinstance(before.body[0].value, ast.Constant)
            and isinstance(before.body[0].value.value, str)
        )
        header = "\n" + "\n".join(f" {line}" for line in lines) + "\n\n"
        if has_doc:
            node = before.body[0]
            token = next(
                t
                for t in tokenize.generate_tokens(io.StringIO(source).readline)
                if t.type == tokenize.STRING
                and t.start == (node.lineno, node.col_offset)
            )
            if not token.string.startswith('"""'):
                raise ValueError(f"{path}: add metadata manually to this docstring")
            parts = source.splitlines(keepends=True)
            offset = (
                sum(len(line) for line in parts[: token.start[0] - 1])
                + token.start[1]
                + 3
            )
            result = source[:offset] + header + source[offset:]
        else:
            parts = source.splitlines(keepends=True)
            offset = 0
            for index, line in enumerate(parts[:2]):
                if (index == 0 and line.startswith("#!")) or re.search(
                    r"coding[:=]\s*[-\w.]+", line
                ):
                    offset += len(line)
                else:
                    break
            result = source[:offset] + '"""' + header + '"""\n\n' + source[offset:]
        after = ast.parse(result)
        if has_doc:
            before.body.pop(0)
        after.body.pop(0)
        if ast.dump(before, include_attributes=False) != ast.dump(
            after, include_attributes=False
        ):
            raise ValueError(f"{path}: header would change executable code")
    elif path.suffix in {".js", ".mjs", ".ts", ".tsx"}:
        result = "".join(f"// {line}\n" for line in lines) + "\n" + source
    else:
        raise ValueError(f"{path}: unsupported source type")
    path.write_text(result, encoding="utf-8")
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", help="Explicit first-party source files")
    args = parser.parse_args()
    timestamp = datetime.datetime.now().astimezone().strftime("%Y/%m/%d %H:%M")
    for name in args.paths:
        path = Path(name).resolve(strict=True)
        if not path.is_relative_to(ROOT) or EXCLUDED.intersection(
            path.relative_to(ROOT).parts
        ):
            parser.error(f"Refusing to modify excluded path: {name}")
        print(f"{'updated' if add_header(path, timestamp) else 'unchanged'}: {name}")


if __name__ == "__main__":
    main()
