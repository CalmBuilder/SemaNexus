<!--
@Time    : 2026/12/02 11:44
@Author  : zhanglp8181
@File    : CLAUDE.md
@Software: PyCharm
SPDX-License-Identifier: Apache-2.0
-->

# SemaNexus

Full-stack repo: Next.js frontend (`/frontend`) + FastAPI backend (`/semanexus`).

This file is for **SemaNexus maintainers**. User/partner agent skills live in
`skills/` — start at [`AGENTS.md`](./AGENTS.md).

## Dev Commands

Backend commands run from the repo root:

| Command | Description |
|---|---|
| `uv run uvicorn semanexus.server.__main__:create_app --factory --reload --host 127.0.0.1 --port 3001` | Start FastAPI on :3001 with hot reload |
| `uv run python -m semanexus.server` | Start FastAPI on :3001 without reload (what the container runs) |
| `uv run python -m semanexus.ingestion_service` | Start the ingestion service on :3002 |

**Backend tests: run `dev_tools/run_tests.sh [pytest args]` (or `make test ARGS=...`).** Plain
`uv run pytest` fails without a database (`connection refused` / `KeyError: POSTGRES_USER`) and
the Kumo tests need `--extra kumo`. The script starts a disposable Postgres on :5433, applies
migrations and runs pytest; `dev_tools/run_tests.sh --down` removes it. Don't reset or reuse the
dev `postgres` compose volume for tests.

The app factory is `create_app()` in `semanexus/server/__main__.py` — there is no
`semanexus/server/main.py`.

## Frontend Rules

In [`frontend/CLAUDE.md`](./frontend/CLAUDE.md), loaded when working under `frontend/`.

## Backend Rules

- **The store is Postgres.** `semanexus/dal/` queries it with SQLAlchemy Core (no ORM); `semanexus/dal/schema.py` is the single source of truth for the schema and `semanexus/dal/session.py` owns the pooled engine. Schema changes go through Alembic — `uv run alembic revision --autogenerate -m "..."` — never by hand-editing a migration that has been applied. Several column types and constraints are deliberate and non-obvious — read the comments in `schema.py` before changing a table.
- **Formatting/Linting**: Run `uv run ruff check semanexus/` and `uv run ruff format semanexus/` from repo root before committing.
- **Dependencies**: Managed with `uv`. Add dependencies via `uv add`, not pip. Do not edit `pyproject.toml` manually for deps.
- **API prefix**: All routes under `/api/`. Routes live in `semanexus/server/datasources/router.py`, orchestration in `semanexus/server/datasources/service.py`.
- **Type hints**: Required on all function signatures.
- **Exception handlers**: Use plain `def` (not `async def`) for `@app.exception_handler` functions. They perform no async I/O, so synchronous handlers are preferred.
- **Blocking proxy I/O**: The semantic reset route uses plain `def` so FastAPI dispatches its synchronous ingestion-service HTTP request to a worker thread, not the event loop. Keep that dispatch when modifying the route; scoped and unscoped resets still return the same 202 response.

## Git

- 提交标题和正文使用中文，写清改动目的、主要内容、验证结果及尚未解决的问题；
  未执行的验证要如实说明。不要添加 `Co-Authored-By` 尾注。
- 功能同步发布前须在隔离环境用真实浏览器验证关键操作，并使用真实模型对合成数据完成语义编译或问数、核对实际落库和业务结果；记录场景与验证边界。
- 上述回归通过后再提交并推送。确认远端代码检查通过后发布 Release，将对应提交和下次比较基点记入本地维护记录。
- Sign off every commit (`git commit -s`). The `DCO` check fails a PR to `main` if any commit lacks a `Signed-off-by:` trailer. The check skips merge commits and commits whose author email is a `[bot]@users.noreply.github.com` address, so it does not guarantee a sign-off on every commit.
- Branch from `main`.

提交说明示例：

```text
完善项目维护与提交规范

改动目的：明确本地维护记录和提交说明的使用方式。
主要改动：补充中文提交说明格式与维护记录要求。
验证情况：核对文档链接及 Git 忽略规则。
```

`git commit -s` 自动生成的 `Signed-off-by:` 保持 Git/DCO 约定即可。

### Opening a PR

**A PR is not done until every GitHub Actions workflow passes.** After opening
one, poll `gh pr checks <number>` until no check is pending, then fix whatever
failed and push again — repeat until the run is green. Report the final state
honestly; do not hand back a PR with unexamined or failing checks.

Run these locally first — they are the same gates CI applies, and catching a
failure here costs seconds instead of a CI round-trip:

| Check | Command | Catches |
|---|---|---|
| Ruff | `uv run ruff check semanexus/ && uv run ruff format --check semanexus/` | Backend lint/format |
| Pytest | `uv run pytest semanexus dev_tools -q` | Backend tests |
| OpenAPI | `uv run python -m dev_tools.generate_backend_openapi` | **Stale `docs/openapi/*.json`** |
| Frontend | `cd frontend && npx prettier --check . && pnpm lint && pnpm build` | Format, lint, build |

The OpenAPI one is the easy one to miss: `docs/openapi/backend.json` and
`ingestion.json` are committed, and the spec embeds each route's **docstring**.
Editing a docstring on any `@router` handler — not just changing a signature or
model — makes the committed spec stale and fails "Backend spec is up to date".
Regenerate and commit the result whenever a route's code or docs change.
