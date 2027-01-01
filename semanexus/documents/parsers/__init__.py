# All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""One parser per format, chosen by :func:`create_parser`."""

from semanexus.documents.parsers.base import DocumentParser
from semanexus.documents.parsers.registry import create_parser

__all__ = ["DocumentParser", "create_parser"]
