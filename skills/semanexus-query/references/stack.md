<!--
@Time    : 2026/12/02 14:00
@Author  : zhanglp8181
@File    : stack.md
@Software: PyCharm
SPDX-License-Identifier: Apache-2.0
-->

# SemaNexus integration context

## Authentication

Browsers normally use a Better Auth session cookie. A trusted service may
forward the user's SSO ID token as `Authorization: Bearer <jwt>`; the gateway
verifies its signature, issuer and expiry against the configured provider.
This path does **not** check the token audience. The token must map to an
existing user by email or SSO subject; there is no shared service secret.

Credential resolution in `frontend/auth/resolve-user.ts` checks the session
cookie, an API token, an OAuth bearer, and then an SSO ID token. An invalid or
revoked API token is not retried as another credential type. MCP authorization
uses each caller's own identity.

## Models

Configure the model endpoints and credentials for the deployment. Each role
uses endpoint, API key and model settings. When a role-specific setting is
absent, shared defaults such as `DEFAULT_MODELS_API_KEY` may apply. The roles
cover reasoning, non-reasoning, embedding and reranking.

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
