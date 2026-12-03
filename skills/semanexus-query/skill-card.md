<!--
@Time    : 2026/12/02 14:00
@Author  : zhanglp8181
@File    : skill-card.md
@Software: PyCharm
SPDX-License-Identifier: Apache-2.0
-->

# SemaNexus query

Query SemaNexus through MCP or the REST gateway and validate the answer.

## Workflows

- Check readiness and discover meaning through the semantic layer.
- Validate the SQL, rows, units, filters, truncation and final answer.
- Report missing evidence instead of treating a successful request as a correct answer.

## Limitations

- Does not mutate semantic definitions or expose a raw database browser through MCP.
- An unverified SQL connection is not proof that a live query succeeds.

## Evaluation status

The local evaluation cases are in `evals/evals.json`. No evaluation signature
or benchmark has been generated for this renamed version.
