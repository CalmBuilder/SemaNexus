<!--
@Time    : 2026/12/02 11:44
@Author  : zhanglp8181
@File    : README.md
@Software: PyCharm
SPDX-License-Identifier: Apache-2.0
-->

# 开发工具 / dev_tools

[中文](#中文) · [English](#english)

## 中文

本目录提供本地环境启动、测试数据库初始化、数据接入和 OpenAPI 文档生成工具。

| 路径 | 用途 |
| --- | --- |
| `setup_env.sh` | 通过 Docker Compose 启动所选开发环境。 |
| `local_ingest.py` | 将本地 PostgreSQL 数据源接入 pgvector 存储。 |
| `generate_backend_openapi.py` | 将 FastAPI OpenAPI 规范输出到 `docs/openapi/`，CI 也会运行它。 |
| `release_helm_chart.py` | 打包 Chart；发布时必须明确指定 OCI 图表仓库和镜像仓库。 |
| `_add_spdx_headers.py` | 为指定的第一方源码添加作者信息和 SPDX 许可证标识。 |
| `fixtures/` | CI 使用的数据库测试夹具。 |

`fixtures/` 中的夹具供 `semanexus/dal/tests/test_golden.py` 和 `semanexus/connectors/tests/test_postgres.py` 使用。修改夹具会改变 CI 所验证的内容。各测试数据库的用途见[夹具说明](./fixtures/sql/README.md)。

下面的命令展示测试数据库的初始化和回归方式。请在专用测试环境中执行，`--reset` 会重置对应的测试数据。

```bash
docker compose up -d postgres
uv run --no-sync python -m dev_tools.fixtures.seed_fixtures
uv run --no-sync alembic upgrade head
uv run --no-sync python -m dev_tools.fixtures.seed_graph_fixture --reset
uv run --no-sync pytest semanexus dev_tools -q
```

### 统一启动入口

项目根目录的 `./app.sh` 是推荐的日常入口。`start source`（或直接运行 `./app.sh`）使用 Docker 运行数据库，应用本身从源码运行；`start docker` 使用 Docker 运行数据库和应用。启动会检查应用端口，自动准备缺失的源码依赖、等待数据库健康、执行 Alembic 和保留旧统计数据的 Prisma 迁移，再按数据接入、后端、前端的顺序等待就绪。重复启动已就绪的应用不会重复创建进程。

```bash
./app.sh init                  # 仅在 .env 不存在时创建模板，随后编辑配置
./app.sh start source          # 在本机使用源码启动
./app.sh restart docker        # 切换到 容器方式
./app.sh start --force         # 强制释放应用端口后启动源码方式
./app.sh restart docker --force # 强制释放应用端口后切换到 容器方式
./app.sh status                # 任一应用服务未就绪时返回非零状态
./app.sh logs backend -f       # 也可选择 frontend、ingestion、db
./app.sh logs backend-migrate  # 后端迁移日志；frontend-migrate 也可查看
./app.sh logs frontend-build    # 前端构建日志
./app.sh stop                  # 只停止本入口管理的应用，数据库和数据卷保留
```

首次构建 Docker 镜像及首次安装依赖需要访问相应软件仓库。源码方式使用 Python 3、uv、Node.js、pnpm、Linux `/proc`、`ss`（iproute2），并需要 Linux 内核及 Python 支持 pidfd；两种方式都需要支持 `!override` 和 JSON 配置输出的 Docker Compose。源码方式启动前会构建前端，应用进程不自动重载；修改源码后执行 `./app.sh restart`。`./app.sh setup source` 可手动同步依赖，`./app.sh setup docker` 可手动构建镜像。启动不会删除数据卷；普通启动发现端口占用时会停止并提示。

显式使用 `--force` 时，启动器会检查全部应用端口，只结束当前用户可识别的监听进程；这些进程可能属于其他项目，未保存的工作可能丢失。它先发送 `SIGTERM`，占用者仍不退出时再使用 `SIGKILL`。已由本入口启动的应用会重启；同一工作目录下的对应应用容器也可被停止。PostgreSQL 等受保护的数据库进程、其他用户进程、其他项目容器或归属不明的占用者不会被强停，遇到这些情况启动会报错。此功能需要 Linux 的 `ss` 和支持 `pidfd` 的 Python；同一工作目录中运行在其他端口的 Next.js 服务也不会被结束。

源码方式会为新启动的每个服务记录随机实例标记。状态检查先核对端口监听者，再访问健康接口；停止或重启时会核对进程身份并使用 pidfd 清理有标记的残留进程，包括脱离原进程组的子进程。如果进程缺少标记或身份无法确认，启动器会报错并要求人工核实；即使主进程已停止，如果应用端口仍被监听，普通 `stop` 也会提示。旧版本启动的实例要先正常重启，才能获得新的实例标记。`app.sh` 不会在后台持续监控，尚未运行检查或重启命令时，仍在监听的残留进程可能继续处理请求。

默认读取根目录 `.env`。`POSTGRES_PORT` 是数据库宿主机端口，`APP_URL` 应为浏览器实际访问的地址。新环境使用 `semanexus` Compose 项目。已有数据库及数据卷应根据实际 Compose 项目和本地覆盖文件妥善保存；切换配置前请核对容器名、端口和数据卷。

以下可选环境变量用于隔离不同部署：`APP_ENV_FILE` 指定配置文件，`APP_COMPOSE_PROJECT` 指定 Compose 项目名，`APP_COMPOSE_OVERRIDE` 指定附加覆盖文件（设为 `none` 时不加载本地覆盖文件），`APP_RUNTIME_DIR` 指定状态及日志目录；`APP_FRONTEND_PORT`、`APP_BACKEND_PORT` 和 `APP_INGESTION_PORT` 指定新配置的宿主机端口。已有 `.env.compose.local` 中显式指定的端口优先。源码方式以 `127.0.0.1` 连接容器数据库，Docker 方式使用 Compose 网络。两种方式共享所选 Compose 项目的数据库卷，切换方式时不要改变项目名或覆盖文件。同一工作副本的前端共享 Next.js 构建目录，只能同时运行一个；需要并行运行时使用不同工作副本。

启动会应用项目已有的数据库迁移，并按 `.env` 中的管理员配置创建或更新管理员账号。数据接入服务启动时会处理已配置的数据源；如果设置中启用了语义编译，也会启动编译任务。停止不会删除数据库；如需停止数据库容器，应使用对应 Compose 项目的 `stop postgres`，不要使用带 `-v` 的清理命令。

### 手动本地开发

首次配置时，在项目根目录复制 `.env.example` 并填写 `POSTGRES_PASSWORD`、`PGADMIN_PASSWORD`、`AUTH_SECRET`、`SEMANEXUS_ADMIN_EMAIL` 和 `SEMANEXUS_ADMIN_PASSWORD`，然后安装前端和 Python 依赖。

```bash
cp .env.example .env
cd frontend && pnpm install
```

回到项目根目录后运行 `uv sync`。项目中的 `./dev_tools/setup_env.sh` 提供另一种 Compose 启动方式；日常使用建议优先使用上面的 `./app.sh`，以复用本机独立数据库和统一的状态、日志管理。

`--dev` 模式下可在两个终端分别运行以下命令。

```bash
cd frontend && pnpm dev
```

```bash
uv run uvicorn semanexus.server.__main__:create_app --factory --reload --host 127.0.0.1 --port 3001
```

网页默认位于 `http://localhost:3000`，后端位于 3001 端口。应用工厂是 `semanexus/server/__main__.py` 中的 `create_app()`。使用 `uv run python -m semanexus.server` 可以不带热重载启动同一服务。

`--ds` 模式让容器中的前端通过 `host.docker.internal:3001` 访问本机后端。在原生 Linux Docker 环境中，可能需要配置 `host-gateway` 或 Docker 网桥地址。`PYTHON_API_URL` 指定前端服务访问后端的地址。Compose 使用的端口和凭据来自项目根目录 `.env`。

停止服务可使用 `docker compose down`。若执行 `docker compose down -v`，Compose 管理的数据卷也会被删除，包含数据库数据。

项目还提供根目录的 `Dockerfile`、`frontend/Dockerfile` 和 `helm/semanexus/`，用于构建镜像及部署到 Kubernetes。部署步骤见[部署说明](../DEPLOYMENT.md)。

## English

Local development helpers: environment setup, database seeding, and ingest.

## Layout

| Path | What it is |
|---|---|
| `setup_env.sh` | Brings the docker-compose stack up. Human-invoked. |
| `local_ingest.py` | Ingests the local Postgres source into the pgvector store. |
| `generate_backend_openapi.py` | Dumps the FastAPI OpenAPI specs to `docs/openapi/`. Run by `ci-openapi.yml`. |
| `release_helm_chart.py` | Packages the chart with explicit OCI chart and image repositories; supports a no-publish dry run. |
| `_add_spdx_headers.py` | Adds author metadata and the SPDX license identifier to selected first-party files. |
| `fixtures/` | The test fixtures. **CI depends on these** — see below. |

Everything under `fixtures/` builds the databases that `semanexus/dal/tests/test_golden.py`
and `semanexus/connectors/tests/test_postgres.py` replay against, and is driven by
`.github/workflows/ci-python.yml`. Changing it changes what CI proves. See
[`fixtures/sql/README.md`](./fixtures/sql/README.md) for what each fixture
database covers and why.

```bash
docker compose up -d postgres
uv run --no-sync python -m dev_tools.fixtures.seed_fixtures          # pagila + chinook
uv run --no-sync alembic upgrade head
uv run --no-sync python -m dev_tools.fixtures.seed_graph_fixture --reset
uv run --no-sync pytest semanexus dev_tools -q
```

## Running locally

The **frontend** (`frontend/`) and the **Python API** (`semanexus/`) must both be running.

### One-time setup

```bash
cp .env.example .env   # then set POSTGRES_PASSWORD, PGADMIN_PASSWORD, AUTH_SECRET, SEMANEXUS_ADMIN_EMAIL and SEMANEXUS_ADMIN_PASSWORD
cd frontend && pnpm install
uv sync                # from the repo root
```

### Start development

Full stack (infrastructure + Next.js + FastAPI):

```bash
./dev_tools/setup_env.sh
```

Or infrastructure only (Postgres, pgAdmin, ingestion service):

```bash
./dev_tools/setup_env.sh --dev
```

Then start the app manually:

```bash
cd frontend && pnpm dev   # Next.js on port 3000
uv run python -m semanexus.server   # FastAPI on port 3001 (from the repo root)
```

Open **http://localhost:3000**.

### Optional

- Override the API URL: set **`PYTHON_API_URL`** (used by Next rewrites and server-side API calls).

## `setup_env.sh`

Brings up the SemaNexus environment via `docker compose`.

| Command | What it starts |
|---|---|
| `bash ./dev_tools/setup_env.sh` | Full stack with Postgres, pgAdmin, ingestion, and the `semanexus/server` and `semanexus/web` images. |
| `bash ./dev_tools/setup_env.sh --dev` | Infra only. You run `semanexus` / `semanexus-frontend` locally yourself. |
| `bash ./dev_tools/setup_env.sh --ds` | Infra **+** `semanexus-frontend` in docker. You run `semanexus` locally on `:3001`; the containerised frontend reaches it via `host.docker.internal:3001`. |

### Endpoints

| Service | URL |
|---|---|
| Postgres | `localhost:5432` |
| pgAdmin | <http://localhost:5050> |
| SemaNexus ingestion service | <http://localhost:3002> |
| SemaNexus frontend (full stack only) | <http://localhost:3000> |
| SemaNexus backend (full stack only) | <http://localhost:3001> |

### `--dev` workflow

After `./dev_tools/setup_env.sh --dev` brings the infra up, start the apps locally in two terminals:

```bash
# terminal 1 — Next.js
cd frontend && pnpm install && pnpm dev

# terminal 2 — FastAPI (from the repo root)
uv sync
uv run uvicorn semanexus.server.__main__:create_app --factory --reload --host 127.0.0.1 --port 3001
```

The app factory is `create_app()` in `semanexus/server/__main__.py`; there is no
`semanexus/server/main.py`. `uv run python -m semanexus.server` starts the same app without
`--reload` — that is what the container runs.

### `--ds` workflow

`--ds` runs the Next.js frontend in docker but expects you to run the FastAPI backend locally — useful when you're iterating on backend Python code but don't care about rebuilding the frontend.

The frontend image is rebuilt with `PYTHON_API_URL=http://host.docker.internal:3001` baked into its Next.js rewrites, so requests from the browser hit the host's `:3001`.

```bash
bash ./dev_tools/setup_env.sh --ds

# then, on the host:
uv sync
uv run uvicorn semanexus.server.__main__:create_app --factory --reload --host 127.0.0.1 --port 3001
```

> Linux note: `host.docker.internal` works out-of-the-box on Docker Desktop (macOS / Windows). On native Linux Docker you may need to add `--add-host=host.docker.internal:host-gateway` or bind the backend to `0.0.0.0` and use the docker bridge IP.

### Configuration

Service ports and credentials come from `.env` at the repo root (read by `docker compose` automatically). See the root `README.md` and `CLAUDE.md` for the full variable list.

### Stopping

```bash
docker compose down       # stop everything
docker compose down -v    # stop + wipe volumes (Postgres, pgAdmin data)
```

## Container & Kubernetes deployment

This repo ships Dockerfiles and a Helm chart for running the stack in
Kubernetes:

- `Dockerfile` — backend (FastAPI / uvicorn)
- `frontend/Dockerfile` — frontend (Next.js standalone)
- `helm/semanexus/` — Helm chart with deployments, services, optional Ingress,
  HPA, PDB and a sample Postgres manifest
