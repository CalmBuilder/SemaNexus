---
name: semanexus-query
description: >-
  Query SemaNexus and validate what it returns. Use for MCP or REST access,
  readiness, auth, conversations, empty or unanswered ask_question results, and
  checking generated SQL and rows for wrong measures, units, populations,
  lineage, joins, source columns, or truncation.
license: Apache-2.0
metadata:
  version: "0.2.3"
  author: "zhanglp8181"
  tags:
    - semanexus
    - mcp
    - api
    - agents
---

<!--
@Time    : 2026/12/02 14:00
@Author  : zhanglp8181
@File    : SKILL.md
@Software: PyCharm
SPDX-License-Identifier: Apache-2.0
-->

# SemaNexus grounded queries

## Purpose

Query the current SemaNexus implementation from an agent without prescribing a
harness, SDK, or LangGraph template. Typed workflow artifacts, statuses, gates,
and handoffs are in [runtime-contract.yaml](assets/runtime-contract.yaml).

## When to use

Route a question through SemaNexus when an ontology matters most:

- questions are varied, open-ended, and ambiguous;
- data spans many disparate sources with overlapping or conflicting
  definitions;
- meanings must be reused and governed across runs, teams, and agents;
- the model or its context budget can't hold the full documentation;
- users ask in business terms and need routing to the right source and grain.

For a fixed question on one well-modeled source, a direct query may be enough.

## Prerequisites

Use a running SemaNexus deployment and an authenticated MCP or REST client. If SemaNexus is
not running, use `semanexus-setup` first.

## Limitations

This skill reads and validates answers. It does not expose FastAPI directly,
write semantic definitions, publish governed results, or provide a raw-schema
browser. Hand mutations and publication to `semanexus-management`.

## Instructions

1. Call readiness before asking a question.
2. Discover terms and confirm answerability through the semantic layer.
3. Ask through MCP, or use the authenticated Next.js REST gateway as fallback.
4. Validate material intent, SQL, rows, truncation, and prose before presenting
   a claim-bearing answer.

## Prefer MCP for reads

When the harness speaks MCP, use it. The **handshake tool list** is the live
source of truth (`mcp/semanexus_mcp/tools.py`). Do not copy a tool table into the
session; if the handshake and this skill disagree, trust the handshake.

Sequence (the server also advertises this so models do not jump straight to
`ask_question`):

1. `check_readiness` — inspect compilation, configured connections, blockers,
   and unverified checks. `can_execute_sql: null` does not prove live SQL access.
2. `search_terms` — what the nouns mean here.
3. `ask_question` — the answering agent; tens of seconds. Returns `answer`,
   `sql`, `rows` (capped at 100, with `row_count` / `truncated`), and
   `reasoning`, one line per step the agent took.
4. For a claim-bearing answer, validate material intent, generated SQL, returned
   rows, truncation, and prose using
   [query-validation.md](references/query-validation.md).

Everything on MCP **reads**. There is no MCP tool for raw databases, schemas,
or columns on purpose. `describe_table` is the legitimate table view: the
terms a table carries and the stored queries that reference it. Do not route
around it through `information_schema` or a direct database connection; use
`search_terms`, `describe_table`, and `ask_question`.

Connect: `SEMANEXUS_API_URL` is the **web app**. Run `semanexus-mcp`, point the client at
`…/mcp`, user signs in. No token on the MCP server. Details:
repository `mcp/README.md` and `docs/mcp.md`.

## REST fallback and write handoff

When MCP is unavailable, public clients call the authenticated **Next.js
gateway**, not FastAPI
`:3001`. FastAPI trusts the `x-semanexus-user-id` header without checking
it, so a caller could act as any user. Never call `:3001` from a client or
partner app, with or without that header; send every request through the
gateway.

Auth (any of these; resolved in one place):

- Browser session cookie
- API token: `x-api-key: $SEMANEXUS_API_TOKEN` (`Authorization: Bearer` works for
  `semanexus_…` tokens too). Token acts as its owner.
- OAuth bearer issued by SemaNexus (MCP sign-in)

Shapes: `docs/openapi/semanexus-api.json`. Do not scrape all ~87 operations. A write
request hands off to `semanexus-management`; this skill does not turn a read-only
question into a mutation.

### Chat

`POST /api/chat/completions` — SSE `step` / `result` / `error` / `charts`,
then `[DONE]`. Permission `chat:use`; a request with `conversation_id` also
needs `conversation:write`, or it gets 403.

- Omit `conversation_id` for a one-shot (no history, no chart step).
- Supply a client-generated UUID to create or continue a thread (needs
  `chat:use` and `conversation:write`).
- Wait for `[DONE]` before the next turn; overlapping requests return
  **`409 Conversation in progress`**.
- A 404 on a conversation id means it belongs to another user.

See the [streaming Python example](../../README.md#rest-api). Use your
deployment's Web origin. Check the HTTP status and read SSE through `[DONE]`.
Stop on an error event. Report an incomplete answer if the stream ends early
or lacks a result.

For “How many orders shipped last week?”, confirm the shipment date range
and the definition of a shipped order. In the result, check `answer.sql_code`
counts each order once even if it shipped in multiple parcels. Compare
`answer.sql_response_from_db` with `answer.response` before reporting a number.
If SQL counts parcels or the rows cannot support the claim, withhold the
count and explain the gap. See [query validation](references/query-validation.md).

Open an API-created thread in the UI at `/chat?focus=<conversation_id>` when
it belongs to the signed-in user.

### Discovery (semantic layer, not a catalog browser)

MCP first. REST fallback:

- `GET /api/terms` (`query`, `skip`, `limit`)
- `GET /api/terms/{term_id}`
- `GET /api/exploration/tables/{table_id}/details`
- `GET /api/exploration/graph`

Writes and compile reset: `semanexus-management`.

## Validate claim-bearing answers

Do not treat successful execution as sufficient evidence. Before presenting a
decision-facing result, apply
[query-validation.md](references/query-validation.md) to check population,
measure, unit, grain, joins, lineage, status, validity, rows, truncation, and
answer prose. If a material constraint cannot be verified, return the gap rather
than a stronger claim.

## Answers without SQL

An `answer` with empty `sql` and no `rows` is not a failure. The agent returns
one in two cases:

- **Information answer:** a question about the data itself, such as which
  tables exist or what a term means, is answered from the catalog. Check it
  against `search_terms` and `get_term`, and never present it as a computed
  value.
- **Unanswered:** "I couldn't write a query that answers this question…" means
  the agent found no query it could stand behind. Treat it as a gap: run
  `search_terms` for the question's nouns instead of retrying the same
  wording.

## Empty or failed answers

An empty `answer` from `ask_question` or chat, with no SQL and no error → `check_readiness` (or
`GET /api/semantic-compilation/status`) before rewriting the question. A
named database is not proof SQL can execute. See `semanexus-setup`
troubleshooting.

## Examples

- For a grounded count, run `check_readiness`, `search_terms`, and then
  `ask_question`.
- If a response is truncated or violates measure grain, refuse the complete
  claim and follow [query-validation.md](references/query-validation.md).

## Troubleshooting

For empty or failed answers, check readiness and compilation status before
rephrasing. For REST errors, verify the public web origin, authentication, and
conversation ownership before retrying.

## See also

- [stack.md](references/stack.md) — authentication, models, and external integrations
- [query-validation.md](references/query-validation.md) — material intent, SQL,
  rows, and answer checks
- `semanexus-management` — model, modify, and publish through the layer
- `semanexus-setup` — bring-up and MCP OAuth discovery
