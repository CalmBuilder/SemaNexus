"""
 @Time    : 2026/12/02 11:44
 @Author  : zhanglp8181
 @File    : __main__.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

CLI entry point for semantic layer compilation.

Usage:
    python -m semanexus.semantic --database-name <database_name>
"""

from __future__ import annotations

import argparse
import logging
import os

from semanexus.env import load_env

load_env()


def main() -> None:
    locale = os.environ.get("SEMANEXUS_LOCALE")
    english = locale == "en"
    # argparse translates its own headings and error messages through this
    # function. Limit the override to parsing so importing the module does
    # not change messages in applications embedding the compiler.
    original_translation = argparse._
    if not english:
        translations = {
            "usage: ": "用法：",
            "positional arguments": "位置参数",
            "options": "选项",
            "show this help message and exit": "显示帮助信息并退出",
            "the following arguments are required: %s": "缺少必需参数：%s",
            "unrecognized arguments: %s": "无法识别的参数：%s",
            "argument %(argument_name)s: %(message)s": "参数 %(argument_name)s：%(message)s",
            "invalid choice: %(value)r (choose from %(choices)s)": "无效选项：%(value)r（可选：%(choices)s）",
            "expected one argument": "需要一个参数值",
            "expected at least one argument": "至少需要一个参数值",
            "ignored explicit argument %r": "不接受参数值 %r",
            "ambiguous option: %(option)s could match %(matches)s": "选项 %(option)s 有歧义，可能是 %(matches)s",
            "%(prog)s: error: %(message)s\n": "%(prog)s：错误：%(message)s\n",
        }
        argparse._ = lambda message: translations.get(message, message)
    try:
        parser = argparse.ArgumentParser(
            description=(
                "Compile business taxonomy (Term, ColumnAttribute, sample values)"
                if english
                else "SemaNexus：编译业务分类（术语、列属性和示例值）"
            ),
            epilog=(
                "Chinese: SEMANEXUS_LOCALE=zh-CN python -m semanexus.semantic --help"
                if english
                else "English: SEMANEXUS_LOCALE=en python -m semanexus.semantic --help"
            ),
        )
        parser.add_argument(
            "--database-name",
            required=True,
            help=(
                "Database name — must match the SQL connector and tabular ingest."
                if english
                else "数据库名称，必须与 SQL 连接器和表格数据接入使用的名称一致。"
            ),
        )
        parser.add_argument(
            "--log-level",
            default="INFO",
            choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        )
        args = parser.parse_args()
    finally:
        argparse._ = original_translation

    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
        datefmt="%H:%M:%S",
    )

    from semanexus.semantic.compile import run_semantic_compilation
    from semanexus.vdb.postgres import dispose_engine

    try:
        run_semantic_compilation(args.database_name)
    finally:
        dispose_engine()


if __name__ == "__main__":
    main()
