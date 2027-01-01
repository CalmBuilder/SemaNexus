# All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The interface every parser implements."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from semanexus.documents.model import ParsedDocument


class DocumentParser(Protocol):
    """Reads one file into a :class:`ParsedDocument`.

    Raises a :class:`~semanexus.documents.errors.DocumentError` for
    anything wrong with the file. Never opens a URL found in it.
    """

    def parse(self, path: Path) -> ParsedDocument: ...
