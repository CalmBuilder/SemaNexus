<!--
@Time    : 2026/12/02 14:00
@Author  : zhanglp8181
@File    : skill-card.md
@Software: PyCharm
SPDX-License-Identifier: Apache-2.0
-->

# SemaNexus setup

Install and troubleshoot SemaNexus, connect sources, check readiness, and configure MCP.

## Workflows

- Use the local Helm chart for Kubernetes or Docker Compose for one machine.
- Use the existing developer tools for source development and the MCP package for an existing deployment.
- Verify actual source connectivity separately when readiness reports it as unverified.

## Limitations

- Does not change semantic definitions or provide an external GitOps installer.
- Treat data deletion and schema migration according to the user’s explicit authorization.

## Evaluation status

The local evaluation cases are in `evals/evals.json`. No evaluation signature
or benchmark has been generated for this renamed version.
