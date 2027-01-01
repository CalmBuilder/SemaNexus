<!--
@Time    : 2026/12/02 11:44
@Author  : zhanglp8181
@File    : README.md
@Software: PyCharm
SPDX-License-Identifier: Apache-2.0
-->

# SemaNexus · 企业级通用语义层引擎

<img src="./docs/assets/SemaNexus语义层引擎标志.webp" alt="SemaNexus · 企业级通用语义层引擎" width="640">

SemaNexus（语义中枢）取自 Semantic 和 Nexus。它把业务术语、数据表和指标口径连起来，让智能体理解业务含义，并通过结构化数据回答问题。

SemaNexus is an Enterprise Universal Semantic Layer Engine. It connects business terms, database tables, and metric definitions so agents can answer questions about structured data.

[中文](#中文) · [English](#english)

## 中文

[部署与升级](./DEPLOYMENT.md) · [模型交换](https://ossie.apache.org/) · [智能体接入](./docs/mcp.md) · [对话 API](./docs/conversation-api.md)

例如，问“今年有多少订单”时，可分别核对订单总数和有发货记录的订单数，多次发货的订单在后一项中只算一次。问数只允许只读查询。系统可对照参考资料提示时间、分母或统计对象的冲突，仍需用业务标准答案验证。可用 `TEXT_TO_SQL_REACT_EVIDENCE_CONFLICT_CHECK=false` 关闭这一步。

已有发布镜像，可直接安装。请先看[四个制品分别做什么](./DEPLOYMENT.md#四个制品)，再选择[单机 Docker 安装](./DEPLOYMENT.md#单机安装)、[Kubernetes 安装](./DEPLOYMENT.md#集群安装)或[接入智能体](./DEPLOYMENT.md#接入智能体)。

智能体能查阅文档和查询数据库，但业务分析还需要可靠的业务上下文，包括概念是什么意思、数据在哪里、如何关联和计算、从哪里来，以及结果是否可信。本体把这些信息整理为一张可共享、可治理的地图，将人们的问题连接到背后的数据。

SemaNexus 是一个开放的软件库，可以根据现有数据库架构、元数据和查询历史草拟本体，协调不同系统的定义，并通过 MCP、命令行和 API 向智能体提供上下文。它可与已有语义模型配合，并通过 [Apache Ossie](https://ossie.apache.org/) 交换模型。目前首先支持结构化数据分析，也就是自然语言转 SQL。

自动生成的是初稿。模型难以从数据库架构中了解收入确认口径、活跃客户定义等业务规则，因此仍需业务专家修改、验证和认证。可以用真实问题比较同一智能体在有、无本体时的回答准确率及工具调用量；评测题目和标准答案也需要了解业务的人确认。

主要能力包括以下方面。

- **发现**。根据元数据生成本体，连接已有本体和语义模型，构建适合智能体使用的知识图谱。
- **统一含义**。为指标、实体和关系提供业务解释，协调各系统中不一致的定义。
- **验证**。用真实问题检验初稿，对照目录和已检索的定义检查查询，并随回答返回 SQL 和执行步骤。
- **提供上下文**。通过 MCP、命令行和 API 接入智能体。
- **连接数据**。支持 PostgreSQL、MySQL、Oracle Database、Microsoft Fabric 等数据源；连接条件和可选驱动见[数据连接说明](./docs/connections.md)。
- **持续改进**。把经过认证的修正和使用经验反馈到本体。

当问题多样或有歧义、数据跨多个来源、不同系统的定义有冲突、多个团队需要复用含义，或用户只知道业务术语而不知道数据位置时，本体尤其有帮助。如果只有一个建模完善的数据源和一组固定问题，直接使用 SQL 也可能已经足够。

### 统一启动入口

在项目根目录使用 `app.sh` 管理应用。两种启动方式都通过 Docker 启动 PostgreSQL + pgvector，并使用同一套数据库和配置：

```bash
./app.sh start            # 默认：本机源码启动
./app.sh start source     # 本机运行前端、后端和数据接入服务
./app.sh start docker     # 构建并运行应用容器
```

首次使用时需要 Docker Compose、Python 3 和已填写的 `.env`；源码方式还需要 Node.js、pnpm、uv、Linux `ss`（iproute2）及支持 pidfd 的 Linux 和 Python。若没有 `.env`，执行 `./app.sh init` 创建模板，编辑数据库和 pgAdmin 密码、管理员邮箱和密码、`AUTH_SECRET`、`APP_URL` 和模型配置后再启动。已有 `.env` 不会被覆盖。源码依赖缺失时，启动会自动安装；也可提前执行 `./app.sh setup source`。Docker 镜像可通过 `./app.sh setup docker` 提前构建。

常用管理命令：

```bash
./app.sh status                 # 检查数据库和应用是否就绪
./app.sh logs                   # 查看最近的应用日志
./app.sh logs frontend -f       # 持续查看前端日志；backend、ingestion、db 同样可用
./app.sh logs frontend-migrate  # 查看数据库结构同步日志
./app.sh logs frontend-build    # 查看前端构建日志
./app.sh restart                # 按当前模式重启
./app.sh restart docker         # 停止当前应用并切换到 容器方式
./app.sh restart source         # 切换到源码方式
./app.sh start --force          # 明确结束当前用户占用应用端口的进程后启动
./app.sh stop                   # 停止应用，保留数据库容器和数据卷
```

启动前会检查端口、等待数据库就绪，并依次同步后端 Alembic 和前端 Prisma 结构。源码方式会在依赖文件变化时同步对应依赖，然后构建前端并以普通服务方式运行；源码更新后执行 `./app.sh restart` 生效。前端迁移保留旧统计数据；如无法无损升级会停止并给出日志路径。`stop` 和普通启动、重启不会删除数据库数据，也不会强行结束不属于本入口的进程。`--force` 可能结束当前用户在应用端口上运行的其他项目，请确认其可以停止后再使用；PostgreSQL 等受保护的数据库进程、其他用户进程及无法确认归属的容器不会被强停。启动前端时，项目会按照 `.env` 中的管理员配置创建或更新管理员账号。数据接入服务启动后会按现有调度策略处理已配置的数据源；启用了语义编译时也会启动相应任务。

源码服务启动时会记录实例标记。`status` 会同时检查监听端口的归属和健康状态；`stop` 或 `restart` 可以清理身份核实通过的应用残留进程。标记从更新后启动的实例开始生效；旧实例需要正常重启一次。若残留进程无法确认归属，启动器会提示人工检查。`app.sh` 不是持续监控服务：异常发生后到运行检查或重启命令之前，仍在监听的旧进程可能继续响应请求。

已有的 `.env.compose.local` 会继续生效，方便复用现有独立开发数据库。新环境默认使用 `semanexus` Compose 项目，升级时启动器沿用已有的旧项目数据卷。网页地址以 `.env` 的 `APP_URL` 为准。默认源码运行状态和日志保存在 `.app/`。高级隔离配置及故障排查见[开发工具说明](./dev_tools/README.md#统一启动入口)。

### 快速开始

下面使用 Docker Compose 和项目内的 Pagila 测试数据库。需要安装支持 Compose v2 的 Docker、[uv](https://docs.astral.sh/uv/)，并准备一个 OpenAI 兼容模型服务的 API 密钥。示例数据应使用专门的测试环境。

1. 在当前项目目录创建配置文件。

   ```bash
   cp .env.example .env
   ```

   在 `.env` 中设置以下值，将占位内容换成自己的配置。

   ```dotenv
   DEFAULT_MODELS_API_KEY=<your-model-api-key>
   AUTH_SECRET=<a long random string, e.g. from openssl rand -base64 32>
   APP_URL=http://localhost:3000
   POSTGRES_PASSWORD=<a new password>
   CONNECTION_STRINGS=postgresql://postgres:<the same password>@postgres:5432/pagila
   SEMANEXUS_ADMIN_PASSWORD=<a new password>
   PGADMIN_PASSWORD=<a new password>
   ```

   启动前请填写上述凭据。Compose 仅向外提供网页（3000），后端、接入服务、pgAdmin 和 PostgreSQL 的宿主机端口仅绑定到 `127.0.0.1`。`.env.example` 也为各模型角色分别设置了密钥。请将每个 `your-api-key-here` 换成自己的密钥，或删除相应行以回退到 `DEFAULT_MODELS_API_KEY`。

2. 启动 Postgres 并加载项目内的示例数据库。初始化脚本使用 `.env` 中的数据库连接配置，在宿主机连接 Postgres；已有样例表时会跳过导入。

   ```bash
   docker compose up -d --wait postgres
   uv run --env-file .env python -m dev_tools.fixtures.seed_local_postgres
   ```

3. 构建并启动其余服务。

   ```bash
   docker compose up -d --build
   ```

   Compose 会先运行后端 Alembic 迁移和前端 Prisma 结构同步。升级已有数据库时，请先核对并备份数据。对于缺少 `user_id` 列且含有记录的旧版 `frontend.conversation_analytics` 表，Compose 不会清空这些记录；如果 Prisma 无法无损添加必填列，迁移会停止，需要先处理旧数据。Helm 的现有迁移策略不同，详见[部署说明](./DEPLOYMENT.md)。

4. 打开 <http://localhost:3000>，用 `.env` 里的 `SEMANEXUS_ADMIN_EMAIL` 和 `SEMANEXUS_ADMIN_PASSWORD` 登录。界面默认中文，可通过右上角切换 English。启动时会进行数据接入；在「设置 → 功能管理」中启用语义编译，完成后即可开始提问。使用自己的数据库时，可在「设置 → 连接」添加连接，或使用 `CONNECTION_STRINGS`。

5. 在「问答」中提出问题，例如“各电影类别有多少部电影？”核对系统返回的 SQL、处理步骤和实际结果，再确认答案。

6. 对于数据无法回答的问题，例如示例数据库没有广告支出时询问广告投入回报率，通过 MCP 接入的智能体可以先调用 `search_terms` 核对业务含义，再说明缺少的数据并请求澄清。

如果重启后页面缺少左侧导航，浏览器可能保留了过期会话。请清除 `localhost:3000` 的站点数据并重新登录。其他启动问题可查看[安装技能的故障排查](./skills/semanexus-setup/references/troubleshooting.md)。

### 工作原理

系统分两步工作，先生成由人员审核的本体，再由智能体据此回答问题。

| 需要回答的问题 | 本体元素 | 系统中的表示 |
| --- | --- | --- |
| 是什么意思？ | 概念 | 带说明和同义词的术语，例如客户或发票明细 |
| 数据在哪里？ | 映射 | 把术语连接到物理表和列的列属性 |
| 它与什么有关？ | 关系 | 表之间的关联，包括声明的键和经过数据验证的推断关系 |
| 如何计算？ | 指标 | 术语下经过审核、可复用的 SQL 属性 |
| 它从哪里来？ | 血缘 | 术语和属性关联源表、源列，每个回答返回 SQL |
| 是否可信？ | 认证 | 专家审核名称、说明和属性，并标记已认证内容 |

**生成本体。**接入服务读取表、列、键、视图和查询历史；启用时标注个人信息，并将表和列向量化。随后用 SQL 分析每张表的值，模型提出外键候选、连接表、列说明和术语；跨表合并相关术语、验证推断关系、补充 SQL 属性及列属性说明。结果保存在 Postgres，向量保存在 pgvector，可通过 Ossie YAML 导入或导出。人员可用真实问题或 MCP 的 `ask_question` 检验初稿，在界面或 API 中修改并认证；修改会重新向量化并保存。[生成流程图](./docs/architecture.md#generate-an-ontology)区分了模型、SQL 和规则步骤。

**回答问题。**推理模型按需循环调用工具。`retrieve` 按含义和名称检索业务概念、列说明、计算定义及关联路径；`run_sql` 检查表列是否存在且是否已被检索，然后查看数据或测试查询；`submit` 提交最终 SQL 和解释，执行错误会返回模型修正。询问“有哪些表”或“某术语是什么意思”时，系统以 `purpose=information` 检索并直接返回文字，无需 SQL。回答会带上 SQL、执行步骤和图表；界面也可查看结果行并下载 CSV。

对于一人可有多条记录的数据表，可以给已核实的人员标识列加上 `Person identifier` 标签。明确按人统计且查询直接读取该表时，系统用这个标签检查是否把记录数当成了人数。

当全量表和子集表共有地区、类别等字段时，可以给表添加 `Scope:业务称呼` 标签，中英文称呼可分别添加。给只覆盖某个子集的表再加 `Population subset`。问句明确匹配单一统计对象时，系统优先展示对应表，并检查直接汇总是否误用了标明覆盖其他对象的子集表。

工具本身不调用语言模型；可选的 `predict` 会在配置 `KUMO_RFM_API_URL` 后处理预测问题。超过工具调用上限仍没有可接受查询时，智能体会说明当前数据无法回答。[回答流程图](./docs/architecture.md#answer-a-question)列出了工具和限制。

系统兼容 [Apache Ossie](https://ossie.apache.org/)，并使用 [SemaNexus 模型转换器](https://github.com/CalmBuilder/semanexus-ossie-converter)交换模型。可在「设置 → 导入 / 导出」操作，也可调用 `POST /api/model/import` 和 `POST /api/model/export`。跨多张表的术语在 Ossie 可移植视图中显示一张表，完整内容保存在 `SEMANEXUS` 扩展中；其他工具可能忽略或移除该扩展。若文件被修改，重新导入会拒绝不安全的合并。

支持导入 Ossie 0.2 和 0.3 模型，默认导出 0.3。若导入时出现身份冲突（HTTP 409），本次修改不会应用；页面会显示对象路径和相关 ID。请先导出目标目录并核对对象身份。若 ID 对应多个对象或所属上级不一致，应先由目录管理员核实和处理，不能只替换 ID。另一个导入正在运行时会返回 HTTP 503，可稍后重试。

| 组件 | 技术和职责 | 端口 |
| --- | --- | --- |
| 前端 | Next.js、Better Auth、Prisma；网页、登录、权限和公开 API 网关 | 3000 |
| 后端 | FastAPI、LangChain；自然语言转 SQL、目录和本体 API | 3001 |
| 数据接入服务 | FastAPI；数据接入和语义编译 | 3002 |
| MCP 服务 | FastMCP；通过公开 API 提供只读工具 | 3003 |
| Postgres + pgvector | 目录、本体、应用数据和向量 | 5432 |
| HashiCorp Vault | 可选的连接凭据存储 | 不适用 |

浏览器和 API 客户端经 3000 端口访问前端，MCP 客户端经 3003 端口访问 MCP 服务。请将 3001、3002 端口留在私有网络。Web 网关认证用户，后端和接入服务校验由共享 AUTH_SECRET 生成的服务凭据。完整架构图和流水线见 [docs/architecture.md](./docs/architecture.md)。

### 从智能体使用

#### MCP 服务

[MCP](https://modelcontextprotocol.io) 客户端可用只读工具访问本体。每位用户通过 SemaNexus 登录，调用按该用户权限执行。主要工具如下。

| 任务 | 工具 |
| --- | --- |
| 检查能否回答 | `check_readiness` |
| 查看业务术语 | `search_terms`、`get_term`、`get_term_columns`、`get_term_sql_attributes`、`get_sql_attribute`、`describe_table` |
| 提问并获取回答、SQL 和结果行 | `ask_question` |

在项目根目录连接本机服务并启动 MCP。

```bash
SEMANEXUS_API_URL=http://localhost:3000 \
  uvx --from ./mcp semanexus-mcp
```

MCP 说明和固定消息默认中文；设置 `SEMANEXUS_MCP_LOCALE=en` 可切换英文。Cursor 配置文件位于 `~/.cursor/mcp.json`，示例如下。

```json
{
  "mcpServers": {
    "semanexus-mcp": { "url": "http://localhost:3003/mcp" }
  }
}
```

Claude Desktop 的配置文件为 `claude_desktop_config.json`，可使用 [mcp-remote](https://www.npmjs.com/package/mcp-remote)。

```json
{
  "mcpServers": {
    "semanexus-mcp": {
      "command": "npx",
      "args": ["mcp-remote", "http://localhost:3003/mcp"]
    }
  }
}
```

修改配置后重启客户端，并在提示时登录。登录、配置和排错详见 [docs/mcp.md](./docs/mcp.md)。

#### 智能体技能

三个技能分别覆盖安装及就绪检查、模型管理及发布、查询验证。入口是 [AGENTS.md](./AGENTS.md)。

| 技能 | 用途 |
| --- | --- |
| [semanexus-setup](./skills/semanexus-setup/) | 安装、连接数据源、编译和检查就绪状态 |
| [semanexus-management](./skills/semanexus-management/) | 检查、建模、认证、导入导出及发布 |
| [semanexus-query](./skills/semanexus-query/) | 提问并核验 SQL、结果行和回答 |

#### REST API 和命令行

在用户菜单「API 令牌」中创建令牌，向网页服务的 `POST /api/chat/completions` 提问。响应为服务器发送事件流，`result` 事件包含回答，`data: [DONE]` 表示结束。

请求 JSON 可选传入 `"locale": "zh-CN"` 或 `"locale": "en"`，指定该次回答的语言。省略 `locale` 或传入 `null` 时沿用接口原有默认行为。网页会随当前界面语言发送该参数。

```bash
curl -N http://localhost:3000/api/chat/completions \
  -H "x-api-key: $SEMANEXUS_API_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"question": "How many orders shipped last week?"}'
```

下面是使用 Python 读取事件流的示例。

```python
import json
import os

import requests

response = requests.post(
    "http://localhost:3000/api/chat/completions",
    headers={"x-api-key": os.environ["SEMANEXUS_API_TOKEN"]},
    json={"question": "How many orders shipped last week?"},
    stream=True,
    timeout=900,
)
response.raise_for_status()

for line in response.iter_lines(decode_unicode=True):
    if not line or not line.startswith("data:"):
        continue
    payload = line.removeprefix("data:").strip()
    if payload == "[DONE]":
        break
    event = json.loads(payload)
    if event["type"] == "result":
        print(event["answer"]["response"])
        print(event["answer"]["sql_code"])
    elif event["type"] == "error":
        raise RuntimeError(event["message"])
```

事件类型、多轮对话及网关信任边界见 [docs/conversation-api.md](./docs/conversation-api.md)，其他操作见 [OpenAPI 规范](./docs/openapi/semanexus-api.json)。

`make help`、`dev_tools/setup_env.sh` 和 `python -m semanexus.semantic --help` 默认显示中文。使用 `SEMANEXUS_LOCALE=en` 查看英文提示。

### 文档和会话管理

管理员可以在「设置 → 文件管理」上传 DOCX、PPTX、HTML、TXT、Markdown 和 JSON 文件。PDF 需要另配页面解析服务。文件进入队列后依次解析、建立索引。通过 `GET /api/documents/search?query=关键词` 检索文档，可查看命中内容及其所在的章节、页码、幻灯片或 JSON 路径。当前问答智能体尚未直接检索普通文档。

**上传前检查文件内容。** 普通文档由有文件管理读取权限的用户共享，系统不会自动检测文档中的个人信息。系统按内容识别 JSON 对话记录。纯文本聊天或未知角色格式可能被当作共享文档。请先核对[支持的格式和可见范围](./docs/architecture.md#uploaded-files)。

识别到的会话记录归上传者个人使用，可在文件列表查看图谱构建状态、重新构建或删除。已有同名记录按原范围处理，新记录使用统一上传范围。启用「会话概览」后，构建过程还会生成带时间的会话笔记。

「会话记忆」和「从站内对话建立记忆」默认关闭。管理员开启后，超过 30 分钟没有新回答的站内对话可以建立记忆，问答仅检索当前用户的记忆和本人上传的会话。删除站内对话后，后台会清除对应记忆。

### 数据源、模型与预测

#### 数据源

支持 PostgreSQL、MySQL、Oracle Database、Microsoft Fabric、Databricks、Snowflake、ClickHouse、Trino、PrestoDB、Amazon Athena、Amazon Redshift、Google BigQuery、Apache Kyuubi、HeavyDB、DuckDB 和 SQLite。多数连接可通过「设置 → 连接」添加，也可填写 `CONNECTION_STRINGS`；DuckDB 和 SQLite 当前仅支持连接字符串。Fabric 需要额外驱动。连接 URL、数据范围与凭据存储见 [docs/connections.md](./docs/connections.md)。

#### 模型

SemaNexus 不选择或隐藏供应商。请为四类常用角色分别设置 `<ROLE>_ENDPOINT`、`<ROLE>_API_KEY` 和 `<ROLE>_MODEL`，也可以设置 `DEFAULT_MODELS_<FIELD>` 作为共享值。请选择支持结构化输出的模型，并确保接入和查询使用相同的向量模型。可选的第五类角色 `PARSE` 专用于 PDF 和文档内图片，单独配置端点、模型和凭据，不继承默认设置。所有变量见 [`.env.example`](./.env.example)。

#### 预测

设置 `KUMO_RFM_API_URL`，并在端点要求时设置 `KUMO_RFM_API_KEY`，可将预测问题交给外部 KumoRFM 服务。「设置 → 功能管理」中的 Kumo 预测开关默认开启；关闭后不再提供预测工具。系统会将检索到的表数据发送给该端点，表数量上限为 `KUMO_MAX_TABLES`（默认 20）；超出表数量、内存或时间预算的预测会被拒绝。启用前请检查实际发送的数据并完成组织要求的数据审核。

### 评测与贡献

可用业务问题和经过确认的标准 SQL 评测问答结果，分别核对答案、SQL 和数据来源。

欢迎修复缺陷、贡献连接器、文档和示例。提交更改前请阅读[贡献指南](./CONTRIBUTING.md)；集成需求可使用本项目的问题模板。

### 参考文档

| 主题 | 文档 |
| --- | --- |
| Kubernetes 和 Helm 部署 | [DEPLOYMENT.md](./DEPLOYMENT.md) |
| 架构与流水线 | [docs/architecture.md](./docs/architecture.md) |
| 连接、数据范围和 Vault | [docs/connections.md](./docs/connections.md) |
| 登录、单点登录和 API 令牌 | [docs/authentication.md](./docs/authentication.md) |
| 对话 API | [docs/conversation-api.md](./docs/conversation-api.md) |
| MCP 服务 | [docs/mcp.md](./docs/mcp.md) |
| REST API | [OpenAPI 规范](./docs/openapi/semanexus-api.json) |

### 许可证、声明与安全

SemaNexus 采用 [Apache License 2.0](./LICENSE)，SPDX 标识符为 `Apache-2.0`。源文件保留原有版权声明和 SPDX 标头。第三方组件及其许可见 [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md)，容器镜像中的第三方组件见 [CONTAINER_THIRD_PARTY_NOTICES.md](./CONTAINER_THIRD_PARTY_NOTICES.md)。

**声明与免责声明。**本软件可能自动获取、访问或与外部材料交互。外部材料不随本软件分发，受其各自条款、条件和许可约束；使用者负责查阅并遵守适用条款，验证材料的安全性、完整性和适用性。本软件按“现状”提供，不提供任何保证；作者不对外部材料作出保证，也不承担因使用或无法使用本软件及外部材料产生的损失或法律后果。请自行承担使用风险。完整英文原文保留在下方 [Notice and Disclaimer](#notice-and-disclaimer)。

运行时访问的外部材料包括用户配置的模型端点（适用各提供方及模型条款）、仅在设置 `KUMO_RFM_API_URL` 时访问的 KumoRFM 服务（适用 Kumo 条款），以及用户自己的源数据库（适用相应服务协议）。

安全漏洞请按 [SECURITY.md](./SECURITY.md) 中的方法报告。


## English

[Deployment](./DEPLOYMENT.md) · [Evaluation](#evaluate) · [Agent access](./docs/mcp.md) · [Conversation API](./docs/conversation-api.md)

For example, compare all orders this year with orders that have shipments, counting each order once. Chat queries are read-only. When reference evidence is present, the system can flag conflicting periods, denominators or populations. Check results against known answers. Set `TEXT_TO_SQL_REACT_EVIDENCE_CONFLICT_CHECK=false` to disable this review.

Agents can retrieve documents and query databases, but reliability gates agentic analytics: a revenue metric answered faster is worth nothing if the number is wrong. Agents need context to answer accurately: what each business concept means, where it lives, how it connects, how to calculate it, where it comes from, and whether to trust it. An ontology holds that context: a shared, governed map from the concepts people ask about to the data behind them.

SemaNexus is an open library that drafts an ontology from existing context (schemas, metadata, query history), reconciles definitions across systems, and serves it to any agent harness through MCP, CLI, and API. It complements the semantic models you already own, and [Apache Ossie](https://ossie.apache.org/) keeps it portable. Structured data analytics (text-to-SQL) is the first use case; the library will expand to unstructured data and more kinds of grounded agentic analysis.

Ontology generation creates a first draft. Expert edits and certification remain essential, especially for business logic that schemas and metadata don't capture, such as how finance recognizes revenue or which customers count as active. SemaNexus reduces the effort so experts spend their time on the judgment calls.

Judge an ontology by the lift it gives agent answers over the same agent without it: higher accuracy, with fewer tool calls and tokens. Measuring that lift takes evals, and good evals take domain expertise: the questions your users actually ask, with answers someone who knows the business has verified.

It enables developers to:

- **Discover:** generate enterprise ontologies from metadata; connect existing ontologies and semantic models; build AI-ready knowledge graphs.
- **Ground:** give agents trusted business meaning for metrics, entities, and relationships; reconcile inconsistent definitions across systems.
- **Validate:** test a draft with real questions before experts certify it; check generated queries against the catalog and the definitions retrieval surfaced; return the SQL and steps with every answer.
- **Expose:** serve context to any agent harness through MCP, CLI, and API.
- **Learn:** fold certified corrections and usage back into the ontology, so shared context improves with use.

An ontology matters most when:

- questions are varied, open-ended, and ambiguous
- data spans many disparate sources with overlapping or conflicting
  definitions
- meanings must be reused and governed across runs, teams, and agents
- the model or its context budget can't hold the full documentation
- users ask in business terms and need routing to the right source and grain

With one well-modeled source and a fixed set of questions, direct SQL may be
enough.

## Quickstart

From this checkout, run SemaNexus with Docker Compose against the included Pagila
test database. You need Docker with Compose v2, [uv](https://docs.astral.sh/uv/),
and an API key from an OpenAI-compatible model service.

1. Create `.env` in this checkout:

   ```bash
   cp .env.example .env
   ```

   Then set these values in `.env`:

   ```dotenv
   DEFAULT_MODELS_API_KEY=<your-model-api-key>
   AUTH_SECRET=<a long random string, e.g. from openssl rand -base64 32>
   APP_URL=http://localhost:3000
   POSTGRES_PASSWORD=<a new password>
   CONNECTION_STRINGS=postgresql://postgres:<the same password>@postgres:5432/pagila
   SEMANEXUS_ADMIN_PASSWORD=<a new password>
   PGADMIN_PASSWORD=<a new password>
   ```

   Set the credentials above before starting Compose. Only the web app (3000)
   listens on all interfaces. The backend, ingestion service, pgAdmin and
   PostgreSQL bind their published ports to `127.0.0.1`.
   `.env.example` also sets an API key per model role: replace each
   `your-api-key-here` with your key, or delete those lines so they fall
   back to `DEFAULT_MODELS_API_KEY`.

2. Start Postgres and load the included sample database. The seed script reads
   the database settings from `.env`, connects from the host, and skips an
   already-loaded fixture:

   ```bash
   docker compose up -d --wait postgres
   uv run --env-file .env python -m dev_tools.fixtures.seed_local_postgres
   ```

3. Build and start the rest of the stack:

   ```bash
   docker compose up -d --build
   ```

   Compose preserves legacy `frontend.conversation_analytics` rows. If an old
   table contains rows but lacks the required `user_id` column, Prisma stops
   rather than deleting those rows. Inspect the existing data before resolving
   the migration. The existing Helm migration policy differs; see
   [DEPLOYMENT.md](./DEPLOYMENT.md).

4. Open <http://localhost:3000> and sign in with `SEMANEXUS_ADMIN_EMAIL` and
   `SEMANEXUS_ADMIN_PASSWORD` from `.env`. Go to **Settings → Semantic
   Compilation** and turn it on. Ingestion runs at startup; compilation starts
   immediately and reports **Semantic compilation is ready** when it finishes.

5. Ask a question in **Chat**, for example, “How many films are in each
   category?” Check the returned SQL, processing steps, and actual rows before
   relying on the answer.

6. For a question the data cannot answer, an agent connected through
   [MCP](#mcp-server) can search the glossary and explain which data is missing.

If the UI loads without its left navigation after a restart, the browser is
holding a stale session cookie. Clear site data for `localhost:3000` and sign in
again. For other setup failures, see the
[setup skill's troubleshooting guide](./skills/semanexus-setup/references/troubleshooting.md).

## How it works

SemaNexus works in two stages: it generates an ontology that people
certify, and the agent answers questions from it.

The ontology answers six questions, each with its own element:

| Question                 | Element       | In SemaNexus                                                                                                 |
| ------------------------ | ------------- | ---------------------------------------------------------------------------------------------------------------- |
| What does it mean?       | Concept       | A term, such as *Customer* or *Invoice Line*, with a description and synonyms                                    |
| Where is it?             | Mapping       | Column attributes tie each term to the tables and columns that hold it                                           |
| What's connected?        | Relationship  | Joins between tables, including bridge tables: declared keys, plus inferred links confirmed against the data     |
| How do I calculate it?   | Metric        | SQL attributes: reviewed SQL under a term, such as a margin, reused so answers compute each measure the same way |
| Where does it come from? | Lineage       | Each term and attribute links to its source tables and columns, and each answer returns its SQL                  |
| Should I use it?         | Certification | Experts certify names, descriptions, and attributes, and certified elements are marked as reviewed               |

**Generate:** the ingestion service builds a first draft from the source
databases, and people refine it. Semantic compilation starts once you turn it
on in **Settings → Management**.

- **Catalog ingest:** read tables, columns, keys, views, and query history; tag
  PII if you turn on PII detection; embed tables and columns in pgvector.
- **Per table:** profile values with SQL. A model finds foreign key candidates
  and junction tables, writes column descriptions, and names the terms.
- **Across tables:** group copies of a schema into term families, and link
  foreign keys to the terms they reference, keeping an inferred link only when
  the data confirms it. A model attaches foreign key columns left unlinked,
  suggests SQL attributes from query history and for bridge tables, and
  describes each column attribute.
- **Output:** the ontology in Postgres with embeddings in pgvector, which you
  can import or export as Ossie YAML.
- **Certify:** test the draft with real questions in Chat, or with
  `ask_question` over MCP. Refine terms, descriptions, and SQL attributes in
  the UI or through the API, and certify them once they're correct. Edits are
  re-embedded and persisted.

The [Generate tool flow](./docs/architecture.md#generate-an-ontology) shows
which steps call a model and which are SQL or rules.

The result is a semantic graph you can explore in the UI. Selecting a term shows
its description, related terms, mapped columns, and SQL attributes.

**Answer:** the reasoning model answers each question in a loop, choosing one
tool at a time:

- **`retrieve`:** search the semantic layer by meaning and by name for business
  concepts, column meanings, and named calculations. Results come back as
  tables and columns with their descriptions and stored values, definitions
  with their SQL, and join paths. The model searches again whenever something
  is missing.
- **`run_sql`:** look at stored values or test a draft. Before the query runs,
  table and column names are checked against the catalog, and tables against
  what `retrieve` showed.
- **`submit`:** give the final query and an explanation. The query is checked
  and run, and an error goes back to the model to fix. A question about the
  data itself, such as which tables exist or what a term means, is answered in
  words: `retrieve` looks it up with `purpose=information`, and `submit` returns
  the answer without SQL.
- **Result:** the answer comes back with its SQL and the steps it took, and a
  chart in Chat.

No tool calls a language model except `predict`, which answers predictive
questions when `KUMO_RFM_API_URL` is set; see [Predictions](#predictions). If
the model reaches its tool-call limit without an accepted query, the agent
reports that the question can't be answered from this data. The
[Answer tool flow](./docs/architecture.md#answer-a-question) shows the loop,
its tools, and its limits.

In Chat, each answer shows its SQL, and you can view the rows, download them as
CSV, or read them as a chart.

SemaNexus is compatible with [Apache Ossie](https://ossie.apache.org/), the
open standard for exchanging semantic models. The
[SemaNexus model converter](https://github.com/CalmBuilder/semanexus-ossie-converter)
imports and exports model definitions as Ossie YAML.
Use **Settings → Import / Export**, or `POST /api/model/import` and
`POST /api/model/export`. A multi-table term exposes one table in the portable
view and retains the full model in a `SEMANEXUS` extension. Other tools may
ignore or discard that extension. Edited files are rejected when a safe merge
cannot be made.

Ossie 0.2 and 0.3 models can be imported; exports use 0.3. An identity conflict
returns HTTP 409 without applying the import. The page shows object paths and
IDs to compare with an export of the target catalog. If an ID maps to multiple
objects or belongs under a different parent, a catalog administrator must
inspect and resolve that ambiguity; replacing an ID alone is not sufficient.
A concurrent import returns HTTP 503 and can be retried later.

The services behind both stages, and how clients reach them:

```mermaid
flowchart LR
  subgraph clients["Clients"]
    direction TB
    ui["Browser: web UI"]
    rest["Scripts: REST API with API tokens"]
    mcpc["MCP clients: Cursor, Claude Desktop, agents"]
  end
  mcp["MCP server: read-only tools (FastMCP, port 3003)"]
  fe["Web app, auth, API gateway (Next.js, port 3000)"]
  subgraph private["Private network"]
    direction TB
    be["Backend: text-to-SQL agent, catalog and ontology APIs (FastAPI, port 3001)"]
    ing["Ingestion and semantic compilation (FastAPI, port 3002)"]
    pg[("Postgres + pgvector: app data, catalog, ontology, embeddings")]
  end
  src[("Source databases: 16 connectors")]
  models["Model endpoints: OpenAI-compatible (reasoning, non-reasoning, embed, rerank)"]
  vault["Vault (optional): connection credentials"]
  kumo["KumoRFM (optional): predictions"]
  ui --> fe
  rest --> fe
  mcpc --> mcp
  mcp -- "public API" --> fe
  fe --> be
  fe -- "users, sessions, settings" --> pg
  be -- "trigger ingest and compile" --> ing
  be --> pg
  ing --> pg
  be -- "run SQL" --> src
  ing -- "read schema, sample values" --> src
  be --> models
  ing --> models
  be -.-> vault
  ing -.-> vault
  be -.-> kumo
```

| Component           | Technology                        | Role                                                                                 | Port |
| ------------------- | --------------------------------- | ------------------------------------------------------------------------------------ | ---- |
| Frontend            | Next.js, Better Auth, Prisma      | Web UI for chat, catalog, analytics, and settings; auth and RBAC; public API gateway | 3000 |
| Backend             | FastAPI (Python 3.12+), LangChain | Text-to-SQL agent, catalog, ontology APIs                                            | 3001 |
| Ingestion service   | FastAPI (Python 3.12+)            | Ingestion and semantic compilation                                                   | 3002 |
| MCP server          | FastMCP                           | Read-only agent tools over the public API                                            | 3003 |
| Postgres + pgvector | PostgreSQL 17                     | Catalog, ontology, app data, vector store                                            | 5432 |
| HashiCorp Vault     | Optional                          | Connection credential storage                                                        | n/a  |

Browser and API clients go through the web app on port 3000, and MCP clients
through the MCP server on port 3003, which calls the same public API. Keep
ports 3001 and 3002 on a private network. Both Python services verify a gateway credential derived from AUTH_SECRET.

Full pipeline detail, with tool-flow diagrams for generating an ontology and
answering a question: [docs/architecture.md](./docs/architecture.md).

## Use it from your agent

### MCP server

The [MCP](https://modelcontextprotocol.io) server gives any MCP client read-only
tools over the ontology. Each user signs in through SemaNexus, and every
call runs with that user's permissions.

| Job           | Tools                                                         |
| ------------- | ------------------------------------------------------------- |
| Readiness     | `check_readiness`: can this deployment answer anything at all |
| Terms         | `search_terms`, `get_term`, `get_term_columns`, `get_term_sql_attributes`, `get_sql_attribute`, `describe_table` |
| Questions     | `ask_question`: the answer, the SQL, and the rows             |

Run the server against your deployment:

```bash
SEMANEXUS_API_URL=http://localhost:3000 \
  uvx --from ./mcp semanexus-mcp
```

Cursor (`~/.cursor/mcp.json`):

```json
{
  "mcpServers": {
    "semanexus-mcp": { "url": "http://localhost:3003/mcp" }
  }
}
```

Claude Desktop (`claude_desktop_config.json`), bridged with
[`mcp-remote`](https://www.npmjs.com/package/mcp-remote):

```json
{
  "mcpServers": {
    "semanexus-mcp": {
      "command": "npx",
      "args": ["mcp-remote", "http://localhost:3003/mcp"]
    }
  }
}
```

Restart the client after editing its config, then sign in when it prompts.
Sign-in, configuration, and troubleshooting are in [docs/mcp.md](./docs/mcp.md).

### Agent skills

Three skills teach a coding agent to work with SemaNexus. Start at
[AGENTS.md](./AGENTS.md).

| Skill                                                                | Covers                                               |
| -------------------------------------------------------------------- | ---------------------------------------------------- |
| [`semanexus-setup`](./skills/semanexus-setup/)           | Install, connect sources, compile, prove readiness   |
| [`semanexus-management`](./skills/semanexus-management/) | Inspect, model, certify, import/export, and publish  |
| [`semanexus-query`](./skills/semanexus-query/)           | Ask questions and validate the SQL, rows, and answer |

### REST API

Ask a question with `POST /api/chat/completions` on the web app's origin. Mint
an API token under the user menu → **API Tokens**. The response is a
server-sent event stream: a `result` event carries the answer, and
`data: [DONE]` ends the stream.

The request JSON may optionally include `"locale": "zh-CN"` or
`"locale": "en"` to choose the answer language. Omitting `locale` or
passing `null` retains the API's existing default behavior. The web app sends
its current interface language.

```bash
curl -N http://localhost:3000/api/chat/completions \
  -H "x-api-key: $SEMANEXUS_API_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"question": "How many orders shipped last week?"}'
```

```python
import json
import os

import requests

response = requests.post(
    "http://localhost:3000/api/chat/completions",
    headers={"x-api-key": os.environ["SEMANEXUS_API_TOKEN"]},
    json={"question": "How many orders shipped last week?"},
    stream=True,
    timeout=900,
)
response.raise_for_status()

for line in response.iter_lines(decode_unicode=True):
    if not line or not line.startswith("data:"):
        continue
    payload = line.removeprefix("data:").strip()
    if payload == "[DONE]":
        break
    event = json.loads(payload)
    if event["type"] == "result":
        print(event["answer"]["response"])
        print(event["answer"]["sql_code"])
    elif event["type"] == "error":
        raise RuntimeError(event["message"])
```

Event types, multi-turn conversations, and the gateway trust boundary are in
[docs/conversation-api.md](./docs/conversation-api.md). Every other operation is
in the [OpenAPI spec](./docs/openapi/semanexus-api.json).

## Documents and conversations

Administrators can upload DOCX, PPTX, HTML, TXT, Markdown, JSON and, with a
configured page reader, PDF files under **Settings → File Management** or via
`POST /api/documents`. Use `GET /api/documents/search` for matching passages
and source locations. Chat does not yet search ordinary documents.

Check exports before uploading. Documents are shared among file managers and
are indexed without personal data screening. Recognized JSON conversations
belong to the uploader. Plain text chats and exports with unrecognized roles
may become shared documents. See [format and access rules](./docs/architecture.md#uploaded-files).

## Connectors, models, and predictions

### Sources

SemaNexus connects to 16 engines:

- PostgreSQL
- MySQL
- Oracle Database
- Microsoft Fabric (optional drivers)
- Databricks
- Snowflake
- ClickHouse
- Trino
- PrestoDB
- Amazon Athena
- Amazon Redshift
- Google BigQuery
- Apache Kyuubi
- HeavyDB
- DuckDB
- SQLite

Add supported connections under **Settings → Connections**, or list them in
`CONNECTION_STRINGS`. DuckDB and SQLite currently use connection strings only;
Fabric requires optional drivers. See [docs/connections.md](./docs/connections.md)
for URL schemes, scoping, and credential storage.

### Models

SemaNexus uses four general model roles. Configure each role with
`<ROLE>_ENDPOINT`, `<ROLE>_API_KEY`, and `<ROLE>_MODEL`, or fill in the shared
`DEFAULT_MODELS_*` values and override only what differs. Use models that
support structured output, and keep the embedding model the same for ingestion
and queries. Configure the optional [page reader](./docs/architecture.md#page-reader) independently. [`.env.example`](./.env.example) documents every variable.

### Predictions

Set `KUMO_RFM_API_URL` (and `KUMO_RFM_API_KEY` if your endpoint requires
one) and the agent routes predictive questions to KumoRFM. The Kumo prediction
control under **Settings → Management** is enabled by default and can disable it.
KumoRFM runs at the endpoint you set, outside SemaNexus: to answer, the
agent sends it the rows of the tables its search turned up, up to
`KUMO_MAX_TABLES` (20 by default). A prediction that exceeds its table,
memory, or time budget is refused rather than truncated. Review what that
sends, and complete your organization's data review, before you enable it.

## Evaluate

Evaluate answers with business questions and verified reference SQL. Check the
answer, generated SQL, and source data separately.

## Contributing

We welcome contributions: bug fixes, connectors, documentation, and examples.
Please read the [Contributing Guidelines](./CONTRIBUTING.md) before submitting
pull requests.

Use this project's integration request template when proposing an agent
platform, application, or storage integration.

## Reference

| Topic                                   | Doc                                                  |
| --------------------------------------- | ---------------------------------------------------- |
| Kubernetes deployment with Helm         | [DEPLOYMENT.md](./DEPLOYMENT.md)                     |
| Architecture and pipeline steps         | [docs/architecture.md](./docs/architecture.md)       |
| Connections, scoping, and Vault         | [docs/connections.md](./docs/connections.md)         |
| Authentication, SSO, and API tokens     | [docs/authentication.md](./docs/authentication.md)   |
| Conversation API                        | [docs/conversation-api.md](./docs/conversation-api.md) |
| MCP server                              | [docs/mcp.md](./docs/mcp.md)                         |
| REST API                                | [docs/openapi/semanexus-api.json](./docs/openapi/semanexus-api.json) |

## License

SemaNexus is licensed under the [Apache License, Version 2.0](./LICENSE).
SPDX identifier: `Apache-2.0`.

Source files retain their existing copyright and SPDX notices.

Third-party open-source components used by SemaNexus are enumerated, with their
original licenses and project URLs, in
[`THIRD_PARTY_NOTICES.md`](./THIRD_PARTY_NOTICES.md). Components added by the
container images are listed separately in
[`CONTAINER_THIRD_PARTY_NOTICES.md`](./CONTAINER_THIRD_PARTY_NOTICES.md).

## Notice and Disclaimer

NOTICE AND DISCLAIMER: This software automatically retrieves, accesses or
interacts with external materials. Those retrieved materials are not
distributed with this software and are governed solely by separate terms,
conditions and licenses. You are solely responsible for finding, reviewing and
complying with all applicable terms, conditions, and licenses, and for
verifying the security, integrity and suitability of any retrieved materials
for your specific use case. This software is provided "AS IS", without warranty
of any kind. The author makes no representations or warranties regarding any
retrieved materials, and assumes no liability for any losses, damages,
liabilities or legal consequences from your use or inability to use this
software or any retrieved materials. Use this software and the retrieved
materials at your own risk.

External materials SemaNexus interacts with at run time:

- Model endpoints you configure, under each provider's and model's terms.
- The KumoRFM service, only when `KUMO_RFM_API_URL` is set, under Kumo's terms.
- Your source databases, under your agreements for those systems.

## Security

Report security vulnerabilities as described in [SECURITY.md](./SECURITY.md).
