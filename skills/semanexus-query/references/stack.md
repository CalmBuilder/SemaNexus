<!--
@Time    : 2026/12/02 14:00
@Author  : zhanglp8181
@File    : stack.md
@Software: PyCharm
SPDX-License-Identifier: Apache-2.0
-->

# SemaNexus integration context

## Authentication

The gateway checks the browser session, a SemaNexus API token and then a
SemaNexus OAuth access token. An expired or revoked API token ends the request.
Use the API token for scripts. Each MCP client signs in with its own user.
External identity-provider ID tokens are not accepted as API credentials.

## Models

Configure the model endpoints and credentials for the deployment. Each role
uses endpoint, API key and model settings. When a role-specific setting is
absent, shared defaults such as `DEFAULT_MODELS_API_KEY` may apply. The roles
cover reasoning, non-reasoning, embedding and reranking. The optional
`PARSE` page reader uses its own settings. Do not promise document answers
in chat. Administrators can check indexed passages using document search.

`EMBED_ENDPOINT` and `EMBED_MODEL` must agree between ingestion and querying.
Changing the embedding model without rebuilding the vectors breaks retrieval.
See `.env.example` and the project README for current options.

## External integrations

The project returns answers, SQL and result rows. It does not itself schedule
routes or execute an external optimization workflow. A separate integration
must be implemented and authorized before it can use those results.

External clients use the authenticated Next.js gateway, not the internal
FastAPI port. Conversations belong to individual users; wait for a turn to
finish before sending another turn in the same conversation.
