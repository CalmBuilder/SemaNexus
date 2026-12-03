#!/usr/bin/env bash
# @Time    : 2026/12/02 11:57
# @Author  : zhanglp8181
# @File    : app.sh
# @Software: PyCharm
# SPDX-License-Identifier: Apache-2.0

set -euo pipefail
APP_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
if ! command -v python3 >/dev/null 2>&1; then
  printf '%s\n' '错误：需要安装 Python 3，才能运行 app.sh。' >&2
  exit 1
fi
exec python3 "$APP_ROOT/dev_tools/app.py" "$@"
