# SPDX-License-Identifier: Apache-2.0

"""Catch a clear inclusive/exclusive mismatch at an explicit numeric bound."""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from unicodedata import normalize

from sqlglot import exp

_NUMBER = r"[+-]?(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]+)?"
_PREFIX = re.compile(
    rf"(?P<operator>\b(?:at least|at most|no (?:less|more) than|"
    rf"(?:greater|less) than or equal to|more than|greater than|less than|fewer than)\s+"
    rf"|至少|至多|不低于|不少于|不小于|不超过|不高于|不大于|大于等于|小于等于|"
    rf"超过|大于|高于|低于|小于|>=|<=|≥|≤|>|<)"
    rf"\s*[$¥€£]?\s*(?P<number>{_NUMBER})(?![0-9]|[,.][0-9])",
    re.IGNORECASE,
)
_SUFFIX = re.compile(
    rf"(?<![0-9.,+-])(?P<number>{_NUMBER})\s*(?:元|人|件|岁|笔|个)?\s*"
    rf"(?P<operator>以上|以下|及以上|及以下|\bor\s+(?:more|less|fewer)\b)",
    re.IGNORECASE,
)
_OPERATORS = {
    exp.GTE: ">=",
    exp.GT: ">",
    exp.LTE: "<=",
    exp.LT: "<",
}
_WORDING = {
    ">=": (
        "at least",
        "no less than",
        "greater than or equal to",
        "or more",
        "至少",
        "不低于",
        "不少于",
        "不小于",
        "大于等于",
        "以上",
        "及以上",
        ">=",
        "≥",
    ),
    "<=": (
        "at most",
        "no more than",
        "less than or equal to",
        "or less",
        "or fewer",
        "至多",
        "不超过",
        "不高于",
        "不大于",
        "小于等于",
        "以下",
        "及以下",
        "<=",
        "≤",
    ),
    ">": ("more than", "greater than", "超过", "大于", "高于", ">"),
    "<": ("less than", "fewer than", "低于", "小于", "<"),
}


def _literal_number(node: exp.Expression) -> Decimal | None:
    node = node.unnest()
    negative = isinstance(node, exp.Neg)
    if negative:
        node = node.this
    if not isinstance(node, exp.Literal) or node.is_string:
        return None
    try:
        value = Decimal(node.this)
    except InvalidOperation:
        return None
    return -value if negative else value


def threshold_rejection(question: str, statement: exp.Expression) -> str | None:
    """Check an unambiguous comparator in a single SELECT's row filter.

    Restrict this to one stated bound and one comparison with that literal.
    Alternative encodings (e.g. >= 5 as > 4 on integers), compound queries,
    disjunctions and comparisons buried in expressions need more evidence.
    """
    text = normalize("NFKC", question)
    bounds = list(_PREFIX.finditer(text)) + list(_SUFFIX.finditer(text))
    if len(bounds) != 1 or not isinstance(statement, exp.Select):
        return None
    if len(list(statement.find_all(exp.Select))) != 1 or statement.find(exp.Or):
        return None
    where = statement.args.get("where")
    if where is None:
        return None

    bound = bounds[0]
    # A captured strict comparison can be inside a negation we do not parse.
    if re.search(
        r"(?:\b(?:not|never)\s+|[不非]|不得|没有)$",
        text[: bound.start()],
        re.IGNORECASE,
    ):
        return None
    # The alternative can change what inclusion of the bound means.
    remainder = text[: bound.start()] + text[bound.end() :]
    if re.search(r"\bor\b|或者|或是|或", remainder, re.IGNORECASE):
        return None
    value = Decimal(bound["number"].replace(",", ""))
    wording = " ".join(bound["operator"].lower().split())
    expected = next(symbol for symbol, words in _WORDING.items() if wording in words)

    condition = where.this.unnest()
    predicates = condition.flatten() if isinstance(condition, exp.And) else (condition,)
    found: list[str] = []
    for predicate in predicates:
        predicate = predicate.unnest()
        operator = _OPERATORS.get(type(predicate))
        if operator is None:
            continue
        if _literal_number(predicate.expression) == value and predicate.this.find(
            exp.Column
        ):
            found.append(operator)
        elif _literal_number(predicate.this) == value and predicate.expression.find(
            exp.Column
        ):
            found.append(operator.translate(str.maketrans("><", "<>")))

    if len(found) != 1 or found[0][0] != expected[0] or found[0] == expected:
        return None
    return (
        f'Not accepted. The explicit bound "{bound[0]}" requires {expected} {value}, '
        f"but the filter uses {found[0]} at that bound. Correct the filter and submit again."
    )
