<!--
@Time    : 2026/12/02 11:44
@Author  : zhanglp8181
@File    : mcp.md
@Software: PyCharm
SPDX-License-Identifier: Apache-2.0
-->

# SemaNexus MCP

[中文](#中文使用指南) · [English](#how-it-works)

## 中文使用指南

SemaNexus MCP 服务让 Cursor、Claude Desktop、内部智能体及其他支持 [Model Context Protocol（MCP）](https://modelcontextprotocol.io) 的客户端，用自然语言查询数据，并查看回答所依据的语义层。

### 工作方式

MCP 服务是 SemaNexus 公开 API 的 HTTP 客户端，不保存数据库凭据、模型配置或属于服务自身的凭据：

```text
agent harness  ──MCP──▶  semanexus-mcp  ──HTTPS──▶  Next.js (public API)
                                                   │
                                                   ▼
                                        FastAPI, Postgres
```

身份认证和权限检查都由 Next.js 层负责，MCP 服务直接沿用。因此，它可以运行在任何能够访问部署地址的地方；**每个会话只能执行对应用户本来有权执行的操作**，例如查看者只能获得查看者权限允许的结果。

### 运行服务

运行一个 MCP 服务供用户登录，指定 SemaNexus 的 Web 地址即可：

```sh
SEMANEXUS_API_URL=https://semanexus.example.com semanexus-mcp
```

在项目根目录可通过 `uvx` 构建并运行当前检出的代码：

```sh
uvx --from ./mcp semanexus-mcp
```

例如，要连接本机的 Web 应用：

```sh
SEMANEXUS_API_URL=http://localhost:3000 uvx --from ./mcp semanexus-mcp
```

当前服务默认使用中文工具说明、固定提示和问答语言；需要英文时设置：

```sh
SEMANEXUS_MCP_LOCALE=en SEMANEXUS_API_URL=http://localhost:3000 \
  uvx --from ./mcp semanexus-mcp
```

`SEMANEXUS_MCP_LOCALE` 是 MCP 服务进程级设置，对连接该进程的客户端生效，与网页中选择的语言相互独立；更改网页语言不会改变 MCP 语言。修改环境变量后需重启 MCP 服务。

MCP 可执行命令为 `semanexus-mcp`；当前工具、参数和认证配置以运行时握手及本说明为准。

### 连接客户端

将客户端指向服务地址，配置中无需填写凭据：

```json
{
  "mcpServers": {
    "semanexus-mcp": {
      "url": "https://semanexus-mcp.example/mcp"
    }
  }
}
```

本机示例，例如写入 Cursor 的 `~/.cursor/mcp.json`：

```json
{
  "mcpServers": {
    "semanexus-mcp": {
      "url": "http://localhost:3003/mcp"
    }
  }
}
```

末尾的 `/mcp` 是接口路径，不能省略；远程部署时应改为客户端实际可访问的地址。多数客户端只在启动时读取 MCP 配置，因此修改后需要重启客户端。

客户端发现服务需要授权后会提示登录；例如 Cursor 会标记为需要登录。用户看到 SemaNexus 的正常登录页面，并使用该部署配置的 SSO（如果有）。令牌由客户端持有和管理，无需手动创建或粘贴；每次调用都以实际登录用户的身份执行。

连接后可以这样提问：“SemaNexus 中‘活跃客户’是什么意思？上一季度有多少活跃客户？”

### 登录与授权

SemaNexus 本身是授权服务器。MCP 服务不持有客户端 ID、客户端密钥或重定向 URI，因此不需要为每个部署手动配置这些值，也不需要在身份提供方登记客户端；客户端会自动向 SemaNexus 注册。

客户端注册和授权记录存储在 SemaNexus 数据库中，多个副本共享这些记录，重启不会使所有人退出登录。每次调用都从账户读取权限，而不是仅依赖令牌，因此更改角色、封禁用户或删除授权会立即生效。

令牌是非透明令牌；服务通过 SemaNexus 的 OAuth UserInfo 端点逐次检查令牌。该端点使用 Bearer 令牌认证，无需客户端密钥，并在每次调用时检查过期、撤销、客户端及浏览器会话状态。授权必须包含 `openid` scope，这是 Better Auth 的 UserInfo 要求；授权服务器会公布此 scope，使读取 `scopes_supported` 的客户端能够包含它。

如果无法连接 SemaNexus，调用会报告连接错误，而不会误报“请重新登录”，避免在服务不可用时反复要求用户登录。

不能给 MCP 服务本身配置统一令牌。否则所有调用者都会以该令牌所有者的权限和会话历史执行，而协议本身无法显示这种身份替换。

### 连接本机部署

只需修改 `SEMANEXUS_API_URL`。Docker 部署中的 Web 应用使用 `:3000`：

```sh
SEMANEXUS_API_URL=http://localhost:3000 semanexus-mcp
```

登录要求所连接的 SemaNexus 版本支持作为授权服务器运行；已经构建好的旧镜像可能尚不支持。可先检查：

```sh
curl -s -o /dev/null -w '%{http_code}\n' $SEMANEXUS_API_URL/.well-known/oauth-authorization-server
```

预期返回 `200`。如果不是，可从当前检出的代码启动前端（`pnpm dev`），并将 `SEMANEXUS_API_URL` 指向相应端口。

### 工具与使用顺序

这些工具均为只读操作，不修改术语表、目录或底层数据库。

| 工具 | 用途 |
| --- | --- |
| `ask_question` | **主要工具。** 用自然语言提问，取得答案、SemaNexus 执行的 SQL 和结果行 |
| `check_readiness` | 检查该部署是否具备回答问题的基本条件 |
| `search_terms` | 搜索业务术语表 |
| `get_term` | 查看单个术语的描述、同义词和相关术语 |
| `get_term_columns` | 查看术语映射到的物理列 |
| `get_term_sql_attributes` | 查看术语下定义的 SQL 属性 |
| `get_sql_attribute` | 查看单个 SQL 属性的表达式和用途 |
| `describe_table` | 查看某张表关联的术语及引用该表的已保存查询 |

这里刻意不提供浏览数据库、数据模式或原始列的工具：调用方应通过语义层理解数据，目录浏览工具容易让智能体绕过语义层直接推断原始表。需要了解表时，`describe_table` 会返回表所属的术语和引用它的已保存查询。

服务在握手时还会提供工具使用顺序的**说明**，避免模型自行猜测后直接跳到 `ask_question`。一般可先检查就绪状态、搜索术语，最后提问。

#### `ask_question`

回答引用历史会话时，`citations` 可返回已核对的引用情况，包括 `cited`、`read`、`noted`、`unread` 和 `unseen`。这些字段记录智能体实际看到的内容范围，不含原始会话正文。

它调用与 Web 界面相同的 `POST /api/chat/completions`，运行完整的 Text-to-SQL 智能体。该过程包含多次串行模型调用，通常需要几十秒。

接口将答案、SQL 和结果行作为独立字段返回，而非返回 Web 界面的 Markdown，方便智能体直接使用 SQL。最多返回 100 行，`row_count` 和 `truncated` 用来说明结果行数及是否截断。处理期间会发送 MCP 进度通知，对应 Web 界面显示的推理过程。

#### `check_readiness`

回答问题需要两个独立条件：已编译的语义层，用来理解问题；以及可用的数据库连接，用来执行 SQL。若只具备其中之一，术语表和术语解析可能看似正常，但每个问题仍可能在耗费数分钟模型调用后失败，且原因不明确。`check_readiness` 会提前区分这些状态，并一次列出所有阻断项。

`databases` 非空并不代表 `can_execute_sql` 为真：即便原连接已不存在，摄取后的目录仍可能保留，因此数据库名称不能证明查询可执行。读取连接默认还需要管理员权限；查看者在这一检查中可能收到 403，但仍可正常使用问答和目录。这不一定是部署故障或凭据错误，该检查会列入 `unverified`，并根据实际可检查的信息给出判断。

### 配置

| 环境变量 | 默认值 | 含义 |
| --- | --- | --- |
| `SEMANEXUS_API_URL` | `http://localhost:3000` | SemaNexus Web 应用的基础地址 |
| `SEMANEXUS_MCP_LOCALE` | `zh-CN` | MCP 说明、工具描述、固定提示和问答回复的语言；设为 `en` 使用英文 |
| `SEMANEXUS_MCP_PUBLIC_URL` | `http://localhost:3003` | MCP 的公开源地址，不含 `/mcp`。前端必须收到相同值，使签发令牌中的资源地址与客户端使用的地址一致 |
| `SEMANEXUS_MCP_HOST` / `SEMANEXUS_MCP_PORT` | `0.0.0.0` / `3003` | 监听地址和端口，通常无需修改 |
| `SEMANEXUS_MCP_TIMEOUT_S` / `SEMANEXUS_MCP_CHAT_TIMEOUT_S` | `30` / `900` | 普通请求和问答请求的超时时间，单位为秒，通常无需修改 |
| `SEMANEXUS_OPENAPI_SPEC` | 随包提供的规范 | 可选：覆盖工具生成所使用的 OpenAPI 规范路径 |

### 扩展工具范围

工具集合由 [`mcp/semanexus_mcp/tools.py`](../mcp/semanexus_mcp/tools.py) 中的显式允许列表控制。规范中有许多操作，如果全部暴露，智能体选择工具的效果会明显下降；具体操作以当前 OpenAPI 规范和 MCP 握手返回的工具列表为准。

要新增工具，请添加一个 `ToolSpec`，指定 HTTP 方法、路径、面向智能体的名称，以及说明**何时应使用该工具**的描述。如果精选列表中的操作已不在规范中，服务会在启动时报错，避免接口重命名导致工具悄然消失。

参数和描述来自 [`semanexus-api.json`](./openapi/semanexus-api.json)。该规范提交了两份：权威版本位于 `docs/openapi/`，另一份位于 MCP 软件包内，因为服务启动时要读取它，而安装后的环境不一定包含 `docs/` 目录。`pnpm openapi` 会同时生成两份，CI 也会比较两者；不要手动编辑包内副本。

### 常见问题

**客户端无法发现登录方式**：检查 `$SEMANEXUS_API_URL/.well-known/oauth-authorization-server` 是否返回 JSON。如果跳转到登录页，通常表示部署版本早于该路由。

**“Protected resource ... does not match expected ...”**：服务公布的地址与客户端访问地址写法不同，常见情况是 `127.0.0.1` 和 `localhost` 混用。将 `SEMANEXUS_MCP_PUBLIC_URL` 设为客户端实际使用的 URL，或不要设置 `SEMANEXUS_MCP_HOST`。

**“This request carried no signed-in session”**：调用所依赖的授权已在 SemaNexus 中过期或被撤销，请从客户端重新登录。

**`ask_question` 返回空答案，没有 SQL，也没有错误**：运行已结束，但检索未找到足以构建查询的信息。先调用 `check_readiness`；最常见原因是没有配置数据库连接，这时无论如何措辞都无法成功。如果部署已就绪，则可能是问题使用的词汇不匹配，可用 `search_terms` 搜索其中的名词。

**“SemaNexus cannot answer right now”**：通常是语义层从未编译，可用 `check_readiness` 确认。当某个 `conversation_id` 已有一轮回答正在处理时，也会出现此提示。

**客户端没有显示工具**：检查客户端 MCP 日志；服务端日志写入标准错误输出。

Lets any MCP-capable agent — Cursor, Claude Desktop, an internal agent — ask
questions about your data in natural language, and inspect the semantic layer
behind the answers. Anything that speaks [Model Context
Protocol](https://modelcontextprotocol.io) can use it.

## How it works

The server is an HTTP client of the public SemaNexus API. It holds no database
credentials, no model configuration, and no credentials of its own:

```
agent harness  ──MCP──▶  semanexus-mcp  ──HTTPS──▶  Next.js (public API)
                                                   │
                                                   ▼
                                        FastAPI, Postgres
```

Authentication and permission checks already live in that Next.js layer, so the
server inherits them rather than reimplementing them. Two things follow: it can
run anywhere that can reach your deployment, and **a session can do exactly what
the person behind it can do** — a viewer gets a viewer's answers.

## Running it

Run one server; people log in through it. The URL of your SemaNexus deployment is the
only thing it needs to be told:

```sh
SEMANEXUS_API_URL=https://semanexus.example.com semanexus-mcp
```

From the repository root, use `uvx` to build and run this checkout:

```sh
uvx --from ./mcp semanexus-mcp
```

## Connecting a client

Point the client at the URL. There are no credentials in the config:

```json
{
  "mcpServers": {
    "semanexus-mcp": {
      "url": "https://semanexus-mcp.example/mcp"
    }
  }
}
```

Note the `/mcp` suffix: that is the endpoint, not the server's root. Restart the
client after editing its config, since most read MCP configuration only at
startup.

The client sees that the server wants authorization and offers to sign in —
Cursor lists it as needing login. The user gets SemaNexus's ordinary login page, with
whatever SSO that deployment uses, and the client ends up holding a token it
manages itself. Nothing is minted or pasted by hand, and every call runs as the
person who signed in.

Then ask something like *"what does SemaNexus mean by an active customer, and how many
were there last quarter?"*

## Sign-in

SemaNexus is the authorization server. This server holds no client id, no client
secret, and no redirect URI, so there is nothing to configure per deployment and
nothing to register with an identity provider — clients register themselves with
SemaNexus automatically.

Registrations and grants live in SemaNexus's database, so replicas share them and a
restart signs nobody out. Permissions come from the account on every call rather
than from the token, so changing a role, banning a user, or deleting a grant
takes effect immediately.

The tokens are opaque, so the server asks SemaNexus's OAuth UserInfo endpoint to check
each one. That bearer-authenticated endpoint needs no client secret and checks
expiry, revocation, client, and browser-session state on every call. The grant
must include the `openid` scope (Better Auth's UserInfo requirement); SemaNexus
advertises it on the authorization server so clients that copy
`scopes_supported` include it. If SemaNexus cannot be reached the call fails as an
error rather than as "sign in again", so an outage does not send everyone into a
login that cannot succeed either.

There is no way to configure a token for the server itself. One would make every
caller act as its owner — their permissions, their conversation history — and
nothing in the protocol would reveal it.

## Pointing at SemaNexus on your own machine

Only `SEMANEXUS_API_URL` changes. For the Docker stack the web app is on `:3000`:

```sh
SEMANEXUS_API_URL=http://localhost:3000 semanexus-mcp
```

Sign-in needs a SemaNexus new enough to be an authorization server, which an
already-built image may not be. Checking first is worth it, because otherwise the
failure surfaces as a client that cannot log in:

```sh
curl -s -o /dev/null -w '%{http_code}\n' $SEMANEXUS_API_URL/.well-known/oauth-authorization-server
```

A `200` is what you want. Anything else means running the frontend from your
checkout instead — `pnpm dev`, with `SEMANEXUS_API_URL` pointing at its port.

## Tools

Everything here reads. Nothing modifies the glossary, the catalog, or the
underlying databases.

| Tool | What it is for |
| --- | --- |
| `ask_question` | **The primary tool.** Ask a question in plain language; get the answer, the SQL SemaNexus ran, and the rows. |
| `check_readiness` | Whether this deployment can answer anything at all. |
| `search_terms` | Search the business glossary. |
| `get_term` | One term: description, synonyms, related terms. |
| `get_term_columns` | The physical columns a term maps to. |
| `get_term_sql_attributes` | The SQL attributes defined under a term. |
| `get_sql_attribute` | One SQL attribute: its expression and purpose. |
| `describe_table` | The glossary terms a table carries, and stored queries that reference it. |

There is deliberately no tool for browsing databases, schemas, or raw columns.
Consumers are meant to reach the data through the semantic layer, and a catalog
browser invites an agent to reason about raw tables instead. `describe_table`
covers the legitimate case, since what it returns is the terms a table carries
and the stored queries that reference it.

The server also advertises **instructions** at handshake describing how the tools
sequence, which spares the model from inferring it — left to itself it tends to
reach straight for `ask_question`.

### About `ask_question`

It is a call to `POST /api/chat/completions`, the same endpoint the web UI uses,
which runs the full text-to-SQL agent: many sequential model calls, typically
tens of seconds. It returns the answer, the SQL, and the rows as separate fields
rather than the markdown the UI receives, so an agent can use the SQL without
parsing prose. When an accepted answer cites past conversations, it also returns
checked `citations` (`cited`, `read`, `noted`, `unread`, `unseen`) recording
what the answering agent actually saw without exposing transcript text. Results
are capped at 100 rows, with `row_count` and `truncated`
reporting what was withheld. It emits MCP progress notifications as the agent
works, mirroring the reasoning trace the web UI shows.

### About `check_readiness`

Answering a question needs two independent things: a compiled semantic layer to
resolve the question against, and a live database connection to run the SQL on.
Having one without the other is this deployment's most misleading state, because
everything looks healthy — the glossary reads, terms resolve — and every question
still fails, expensively and vaguely, after minutes of model calls.
`check_readiness` tells that apart up front, and reports every blocker at once.

Note that `databases` can be non-empty while `can_execute_sql` is false: the
catalog outlives the connection it was ingested from, so a named database is not
evidence that anything can be queried. Reading connections is also admin-only by
default, so a viewer gets a 403 there while chat and the catalog read fine — that
is neither a broken deployment nor a bad credential, so the fact is reported
under `unverified` and the verdict stands on what could be checked.

## Configuration

| Variable | Default | Meaning |
| --- | --- | --- |
| `SEMANEXUS_API_URL` | `http://localhost:3000` | Base URL of the SemaNexus web app. |
| `SEMANEXUS_MCP_LOCALE` | `zh-CN` | Language for MCP instructions, tool descriptions, fixed messages, and question responses. Set to `en` for English. |
| `SEMANEXUS_MCP_PUBLIC_URL` | `http://localhost:3003` | Public MCP origin, without `/mcp`. The frontend must receive the same value so issued tokens have the resource URL clients use. |
| `SEMANEXUS_API_INTERNAL_URL` | the value of `SEMANEXUS_API_URL` | Where the MCP server itself calls the web app, when the public address does not route from where it runs (for example a container behind a proxy on the same host, such as `http://frontend:3000`). Callers still sign in at `SEMANEXUS_API_URL`. |

Rarely needed: `SEMANEXUS_MCP_HOST` and `SEMANEXUS_MCP_PORT` (bind address and port, default
`0.0.0.0:3003`), `SEMANEXUS_MCP_TIMEOUT_S` and `SEMANEXUS_MCP_CHAT_TIMEOUT_S` (request
timeouts, `30` and `900`), and `SEMANEXUS_OPENAPI_SPEC` (override the spec tools are
generated from).

`SEMANEXUS_MCP_LOCALE` applies to the MCP server process and is independent of
the language selected in the web UI. Restart the MCP server after changing it.

## Extending the tool surface

The tool set is an explicit allow-list in
[`mcp/semanexus_mcp/tools.py`](../mcp/semanexus_mcp/tools.py). The spec publishes many
operations, and exposing all of them would degrade tool selection badly. The
current spec and the MCP handshake are the sources of truth. To
publish another, add a `ToolSpec` naming its method, path, an agent-facing name,
and a description that says *when to reach for it*. Startup fails loudly if a
curated entry no longer exists in the spec, so an API rename cannot silently
drop a tool.

Parameters and descriptions come from
[`semanexus-api.json`](./openapi/semanexus-api.json), which is committed twice: canonically
under `docs/openapi/`, and again inside the package, because the server reads it
at startup and must work from an install where no `docs/` directory exists.
`pnpm openapi` writes both and CI diffs both, so never edit the packaged copy by
hand.

## Troubleshooting

**A client cannot discover how to sign in** — check that
`$SEMANEXUS_API_URL/.well-known/oauth-authorization-server` returns JSON. A redirect to
the login page instead means the deployment predates that route.

**"Protected resource ... does not match expected ..."** — the server advertises
the address it was bound to, and the client is reaching it under a different
spelling of the same host, almost always `127.0.0.1` against `localhost`. Set
`SEMANEXUS_MCP_PUBLIC_URL` to the URL the client uses, or leave `SEMANEXUS_MCP_HOST` unset.

**"This request carried no signed-in session"** — the grant behind the call
expired or was revoked in SemaNexus. Sign in again from the client.

**`ask_question` returned an empty answer, with no SQL and no error** — the run
completed but retrieval found nothing to build a query from. Call
`check_readiness` first: most often no database connection is configured, so no
question can succeed however it is phrased. If the deployment is ready, the
question's vocabulary is the problem — `search_terms` for the nouns in it.

**"SemaNexus cannot answer right now"** — usually the semantic layer was never
compiled; confirm with `check_readiness`. It also appears when a
`conversation_id` already has a turn in flight.

**Client shows no tools** — check the client's MCP logs. The server logs to
stderr.

## Running without a reasoning model (embedding-only MCP mode)

If you use an external coding agent (such as Claude Code, Codex, or Cursor) to
do SQL and ontology reasoning directly over MCP, you can run SemaNexus with
only an embedding endpoint configured and no reasoning model.

In this mode, automated semantic compilation is disabled, so the glossary is
populated by importing a hand-authored or previously exported ontology YAML
(native SemaNexus or Apache Ossie format) that defines `semantic_layer`
terms, column attributes, and SQL attributes via `POST /api/model/import`.
Catalog ingest alone does not create semantic terms; without either semantic
compilation or an imported `semantic_layer`, the glossary MCP read tools return
empty results.

### What works without a reasoning model

- **Startup & catalog ingest**: database connection, schema extraction, and
  embedding generation.
- **Model import**: loading a hand-authored or exported ontology YAML
  containing `semantic_layer` definitions via `POST /api/model/import` (with
  semantic compilation disabled). `POST /api/model/import` defaults to
  `replace=true`, which can delete omitted semantic terms, column attributes,
  SQL attributes, and custom analyses in the imported databases (a term is
  deleted when all of its tables are collectively in the databases named by the
  YAML, even across multiple named databases). An omitted column attribute whose
  owning table (`table_id`) is in an imported database is deleted even if it
  also links to columns in databases outside the import, and that deletion
  cascades to remove those external column links too. Pass `replace=false` to
  skip these scoped deletions of omitted semantics; note that for any term
  included in the YAML, an existing term–table link omitted from `represents` is
  still removed (and the term disappears from glossary reads if that was its
  only table).
- **MCP read & discovery tools (backed by the imported semantic layer)**:
  `search_terms`, `get_term`, `get_term_columns`, `get_term_sql_attributes`,
  `get_sql_attribute`, `describe_table`, and `check_readiness`. Note that with
  imported terms and a catalog, `check_readiness` can report `ready=true`
  without checking reasoning-model availability — that verdict reflects only the
  catalog/glossary/connection checks the signed-in account was permitted to
  perform (a `403` from the connections or databases probe lands in
  `unverified`, whereas a `403` from the semantic-compilation status probe adds
  a blocker and sets `ready=false`), not that `ask_question` will succeed.

### What requires a Reasoning Model

- **`ask_question`**: end-to-end server-side question answering and SQL
  synthesis.
- **Semantic compilation**: LLM-assisted ontology generation and enrichment.
