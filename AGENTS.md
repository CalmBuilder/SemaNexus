<!--
@Time    : 2026/12/02 11:44
@Author  : zhanglp8181
@File    : AGENTS.md
@Software: PyCharm
SPDX-License-Identifier: Apache-2.0
-->

# AGENTS.md — SemaNexus agent entry point

Skills that teach an agent how to **set up** the current SemaNexus implementation and
**use** its ontology layer. They live in **`skills/`** (repo root), one directory
per skill, under the durable `semanexus-*` namespace.

This file is for developers bringing SemaNexus up and partners embedding it in an
agent harness. SemaNexus **maintainers** (build, test, schema, frontend conventions)
stay on [`CLAUDE.md`](./CLAUDE.md). Do not fold those conventions into these
skills.

## Local maintenance records

- Read `changelogs/README.md` when working with local maintenance material.
  This directory is ignored by Git and may not exist in other checkouts; keep a
  separate backup if its contents must survive loss of this checkout.
- For repository commits, follow the Chinese commit-message and sign-off rules
  in [`CLAUDE.md`](./CLAUDE.md#git).

## Which skill to read

- [`skills/semanexus-setup/`](./skills/semanexus-setup/) — Helm (the official
  install), local Compose, developer `--dev` / `--ds`, MCP against an
  already-running instance, and troubleshooting. Start here when SemaNexus is not up yet or something failed
  during bring-up.
- [`skills/semanexus-management/`](./skills/semanexus-management/) — inspect, model,
  **modify**, and safely publish through glossary terms, SQL attributes,
  semantic relationships, model YAML import/export, and governed result
  definitions. MCP cannot write; this skill covers the approved write paths.
- [`skills/semanexus-query/`](./skills/semanexus-query/) — how an
  agent calls SemaNexus (MCP first, REST fallback), discovers meaning through the
  semantic layer, and validates SQL, rows, and answers. Start here when SemaNexus is
  already deployed.

## Workflow ownership and handoffs

| User action | Owning skill |
| --- | --- |
| Install, configure, connect, ingest, compile, prove readiness | `semanexus-setup` |
| Inspect meaning and semantic relationships | `semanexus-management` |
| Design concepts, mappings, relationships, measures, units, grain, and policies | `semanexus-management` → `references/modeling.md` |
| Apply, verify, certify honestly, publish, and roll back | `semanexus-management` → `references/publication.md` |
| Ask descriptive or diagnostic questions and validate SQL, rows, and prose | `semanexus-query` → `references/query-validation.md` |

The composed lifecycle is install/connect/readiness → inspect/model → staged
apply/readback → query validation → governed publication → fresh query readback.
A step that lacks product support must return an explicit gap or receipt rather
than inventing an operation. Authentication, permissions, provenance, and error
handling remain shared concerns rather than separate overlapping skills.

## Sources of truth (do not duplicate)

Skills encode **workflow, order, and pitfalls**. They must not become a second
API catalog or a second installer.

| Job | Owner | Skills do |
| --- | --- | --- |
| Install commands | `DEPLOYMENT.md` (Helm, official), `docker-compose.yml`; `dev_tools/setup_env.sh` for developer workflows | Invoke them; do not write a new installer |
| Live read tools | `mcp/semanexus_mcp/tools.py` (handshake tool list) | Prefer MCP; sequence reads; never copy the tool table |
| REST shapes and permissions | `docs/openapi/semanexus-api.json` | Name the operation and permission; link; do not paste schemas |

MCP is read-only by design. Writes go through the Next.js `/api/...` surface.
The live MCP tool list at handshake is the source of truth if it disagrees
with anything in a skill.

## Local skill validation

The skills are maintained in this repository. Each skill includes `SKILL.md`,
`skill-card.md`, `assets/runtime-contract.yaml`, and `evals/evals.json`.
Run `python dev_tools/check_skill_claims.py` and the skill tests when changing
any skill or its API/tool contract. The eval cases are scenarios, not evidence
that a live model evaluation has run.

These renamed skills do not currently have benchmark reports or signatures.
Do not fabricate either. If a distribution later requires them, use that
repository's actual configured evaluation and signing process before publishing.
Keep credentials and private deployment details out of these files.
