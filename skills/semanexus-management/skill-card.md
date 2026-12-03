<!--
@Time    : 2026/12/02 14:00
@Author  : zhanglp8181
@File    : skill-card.md
@Software: PyCharm
SPDX-License-Identifier: Apache-2.0
-->

# SemaNexus management

Inspect, model, modify and verify the SemaNexus semantic layer.

## Workflows

- Inspect terms, relationships, SQL attributes and model import/export.
- Use the authenticated REST gateway for writes; MCP is read-only.
- Verify persistence and query behavior before claiming a model is published.

## Limitations

- Does not install the service or write arbitrary result rows through MCP.
- Model import and certification do not by themselves prove atomic publication.

## Evaluation status

The local evaluation cases are in `evals/evals.json`. No evaluation signature
or benchmark has been generated for this renamed version.
