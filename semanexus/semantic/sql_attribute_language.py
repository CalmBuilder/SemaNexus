# SPDX-License-Identifier: Apache-2.0

"""Retry SQL attribute display text without regenerating executable SQL."""

from __future__ import annotations

import hashlib
import json
import logging
from typing import Any, Callable

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, ConfigDict, Field

from semanexus.semantic.language import localized_prompt, valid_generated_text

logger = logging.getLogger(__name__)


class _Correction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: str
    name: str = ""
    description: str = ""


class _Corrections(BaseModel):
    model_config = ConfigDict(extra="forbid")

    corrections: list[_Correction] = Field(default_factory=list)


def retry_sql_attribute_labels(
    proposals: list[Any],
    *,
    client: Any,
    invoke: Callable[..., Any],
    context: str,
) -> list[Any]:
    """Return valid proposals, retrying only incorrect display fields once.

    A synthetic key associates the returned text with its original proposal.
    No SQL field is accepted from the retry, so expressions, literals, examples
    and other metadata remain byte-for-byte identical to the initial proposal.
    """
    pending: dict[str, tuple[bool, bool]] = {}
    for index, proposal in enumerate(proposals):
        name_bad = not valid_generated_text(proposal.name)
        description_bad = not valid_generated_text(
            proposal.description, description=True
        )
        if name_bad or description_bad:
            pending[str(index)] = (name_bad, description_bad)
    if not pending:
        return proposals

    instruction = localized_prompt(
        "Complete only the requested English display fields. Return the supplied "
        "key exactly. Do not translate or change SQL, identifiers or literal values.",
        "只补全所请求的简体中文名称或描述，原样返回 key。不得翻译或修改 SQL、"
        "物理标识和枚举原值，不得编造业务含义。",
    )
    fields = [
        {
            "key": key,
            "name": proposals[int(key)].name,
            "description": proposals[int(key)].description,
            "expression": proposals[int(key)].expression,
            "need_name": flags[0],
            "need_description": flags[1],
        }
        for key, flags in pending.items()
    ]
    try:
        result = invoke(
            client,
            [
                SystemMessage(content=instruction),
                HumanMessage(
                    content=f"{context}\n{json.dumps(fields, ensure_ascii=False)}"
                ),
            ],
            _Corrections,
        )
    except Exception:
        logger.warning(
            "SQL attribute language retry failed for %s", context, exc_info=True
        )
        result = None

    corrections: dict[str, _Correction] = {}
    ambiguous: set[str] = set()
    for correction in result.corrections if result else []:
        if correction.key in corrections:
            ambiguous.add(correction.key)
        corrections[correction.key] = correction

    accepted = []
    for index, proposal in enumerate(proposals):
        key = str(index)
        if key not in pending:
            accepted.append(proposal)
            continue
        correction = corrections.get(key) if key not in ambiguous else None
        name_bad, description_bad = pending[key]
        name = correction.name if correction and name_bad else proposal.name
        description = (
            correction.description
            if correction and description_bad
            else proposal.description
        )
        if valid_generated_text(name) and valid_generated_text(
            description, description=True
        ):
            accepted.append(
                proposal.model_copy(update={"name": name, "description": description})
            )
            continue
        fingerprint = hashlib.sha256(proposal.expression.encode("utf-8")).hexdigest()[
            :12
        ]
        logger.warning(
            "SQL attribute incomplete for %s: name=%r, sql_sha256=%s, missing=%s",
            context,
            proposal.name,
            fingerprint,
            ", ".join(
                field
                for field, missing in (
                    ("name", not valid_generated_text(name)),
                    (
                        "description",
                        not valid_generated_text(description, description=True),
                    ),
                )
                if missing
            ),
        )
    return accepted
