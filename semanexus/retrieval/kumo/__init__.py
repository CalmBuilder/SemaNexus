"""
 @Time    : 2026/12/02 11:44
 @Author  : zhanglp8181
 @File    : __init__.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

KumoRFM-backed prediction for the text-to-SQL agent."""

from semanexus.retrieval.kumo.predictor import (
    PredictionContext,
    build_prediction_context,
    run_prediction,
)

__all__ = [
    "PredictionContext",
    "build_prediction_context",
    "run_prediction",
]
