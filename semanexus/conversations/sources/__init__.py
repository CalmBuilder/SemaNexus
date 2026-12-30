# @Time    : 2026/12/03
# @Author  : zhanglp8181
# @File    : __init__.py
# @Software: PyCharm
# SPDX-License-Identifier: Apache-2.0

"""Transcript formats, read into turns.

One module per format, selected by name through :func:`create_source`, in the
same arrangement as :mod:`semanexus.connectors`.
"""

from semanexus.conversations.sources.app import AppChatSource
from semanexus.conversations.sources.base import ConversationSource
from semanexus.conversations.sources.chat import ChatSource
from semanexus.conversations.sources.registry import SOURCE_REGISTRY, create_source
from semanexus.conversations.sources.slack import SlackSource
from semanexus.conversations.sources.slack_api import SlackApiSource

__all__ = [
    "SOURCE_REGISTRY",
    "AppChatSource",
    "ChatSource",
    "ConversationSource",
    "SlackApiSource",
    "SlackSource",
    "create_source",
]
