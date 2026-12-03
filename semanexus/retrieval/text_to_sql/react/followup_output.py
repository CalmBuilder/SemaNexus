"""
 @Time    : 2026/12/02 11:44
 @Author  : zhanglp8181
 @File    : followup_output.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

Detect a count follow-up accidentally returned as distinct detail rows."""

from __future__ import annotations

import re

from sqlglot import exp

_COUNT_REQUEST = re.compile(
    r"有多少|多少(?:人|位|名|条|个|户)|几(?:人|位|名|条|个|户)|"
    r"人数|数量|条数|个数|\bhow many\b|\bcount\b|\bnumber of\b",
    re.IGNORECASE,
)
_DETAIL_REQUEST = re.compile(
    r"列出|列明|名单|明细|逐人|逐个|每位|每人|每名|列表|"
    r"\blist\b|\beach person\b|\bwhich ones\b",
    re.IGNORECASE,
)
_OUTPUT_CHANGE = re.compile(r"改为|改成|改问|换成|instead", re.IGNORECASE)
_PRIOR_MARKER = "\n\nEARLIER USER QUESTIONS:\n"
_LATEST_MARKER = "\n\nLATEST FOLLOW-UP: "


def count_follow_up_rejection(
    question: str, statement: exp.Expression | None
) -> str | None:
    """Refuse distinct detail rows for a count preserved by a follow-up.

    The check applies only to the structured follow-up context supplied by the
    resolver, a prior count request, and a final SELECT DISTINCT with no
    aggregate. Explicit requests for detail or a different output are left
    alone. Aggregate queries, including counts over a DISTINCT subquery, pass.
    """
    if statement is None or _PRIOR_MARKER not in question:
        return None
    _, context = question.split(_PRIOR_MARKER, 1)
    if _LATEST_MARKER not in context:
        return None
    prior, latest = context.split(_LATEST_MARKER, 1)
    if not _COUNT_REQUEST.search(prior) or _DETAIL_REQUEST.search(prior):
        return None
    if _DETAIL_REQUEST.search(latest):
        return None
    if _OUTPUT_CHANGE.search(latest) and not _COUNT_REQUEST.search(latest):
        return None
    if not isinstance(statement, exp.Select) or not statement.args.get("distinct"):
        return None
    if next(statement.find_all(exp.AggFunc), None) is not None:
        return None
    return (
        "Not accepted: the earlier user request asks for a count, and this "
        "follow-up has not requested a detail list. SELECT DISTINCT returns "
        "detail rows instead of that count. Preserve the user's population "
        "and filters and submit an aggregate count at the requested identity "
        "grain; only list individual rows if the user explicitly asks for them."
    )
