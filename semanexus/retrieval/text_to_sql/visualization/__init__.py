"""
 @Time    : 2026/12/02 11:44
 @Author  : zhanglp8181
 @File    : __init__.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

LLM chart recommendations for SQL results (client renders ResultChart specs)."""

from semanexus.retrieval.text_to_sql.visualization.analyze import (
    Visualization,
    analyze_and_visualize,
)

__all__ = ["Visualization", "analyze_and_visualize"]
