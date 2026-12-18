"""
 @Time    : 2026/12/02 11:44
 @Author  : zhanglp8181
 @File    : mode.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

The tools an episode calls, and how it may answer: with SQL, with a KumoRFM
prediction, or either."""

from __future__ import annotations

from enum import StrEnum

from semanexus.infra import feature_flags
from semanexus.retrieval.text_to_sql.react import config


class ToolName(StrEnum):
    RETRIEVE = "retrieve"
    READ_TURN = "read_turn"
    RUN_SQL = "run_sql"
    SUBMIT = "submit"
    PREDICT = "predict"
    GREP = "grep"
    ASK_USER = "ask_user"
    CLARIFY = "clarify"
    SUBJECTS = "list_subjects"
    OUTLINE = "outline_conversations"
    NOTES = "read_session_notes"


ANSWERING_TOOLS = frozenset({ToolName.SUBMIT, ToolName.PREDICT})


class EpisodeMode(StrEnum):
    SQL = "sql"
    PREDICT = "predict"
    AUTO = "auto"


def episode_mode(prediction_override: bool | None) -> EpisodeMode:
    """``True`` forces a prediction, ``False`` forbids one, and ``None`` offers
    both when prediction is enabled and the Kumo endpoint is configured.
    """
    if prediction_override is True:
        return EpisodeMode.PREDICT
    if (
        prediction_override is None
        and config.prediction_enabled()
        and feature_flags.is_flag_enabled("kumo_prediction_enabled")
    ):
        return EpisodeMode.AUTO
    return EpisodeMode.SQL
