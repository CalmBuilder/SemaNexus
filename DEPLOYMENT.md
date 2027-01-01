<!--
@Time    : 2026/12/02 11:44
@Author  : zhanglp8181
@File    : DEPLOYMENT.md
@Software: PyCharm
SPDX-License-Identifier: Apache-2.0
-->

# SemaNexus v0.3.9 部署与使用指南

> **从 v0.3.8 升级至 v0.3.9** 先备份目录数据库，再运行同版本的后端和前端迁移。Alembic 从 `d7f2a9c35e18` 升至 `b7d4e2a9c135`，前端为补充词汇增加编译记录。启用「编译补充资料」后，系统读取「设置 → 语义输入」中的补充词汇。自定义提示词仍用于问答。曾把业务定义放在自定义提示词里的用户，请在下次编译前将需要保留的定义录入补充词汇。再次编译时会清理失去来源的旧注释和未人工维护的派生 SQL 属性，即使开关关闭也会清理。

> **Upgrading from v0.3.8** Back up the catalog and run both migrations before starting ingestion. Supplement Digest now reads names and definitions from Semantic Input. Custom prompts still guide chat. Copy any business definitions you want to keep from custom prompts to Supplements before the next compile. Even with digest disabled, compilation removes orphan notes and uncurated SQL attributes from the old source.

> **从 v0.3.7 升级至 v0.3.8** 先备份目录数据库，使用同一版本的迁移任务、后端、接入服务和 Web。Alembic 从 `11c7b8ff42d2` 升至 `d7f2a9c35e18`，增加文档和分段记录，保留列注释摘要、草稿和已采用的说明。请同步更新调用旧会话文件接口的客户端，文件列表和上传统一为 `/api/documents`，通过 `kind` 区分文档与会话。新会话不再接受自选数据库范围。
>
> **文档处理** 使用单个接入服务副本。待处理文件存放在接入服务的 `DOCUMENTS_PROCESSING_DIR`，默认容器临时目录在容器重建后可能丢失，请等待队列完成后再更新服务，或挂载持久存储。已处理文件保留分段与向量，不保留上传原件。普通文档的检索权限和个人会话不同，请先查看[文件说明](README.md#文档和会话管理)。
>
> **可选的页面解析** 后端与接入服务需配置相同的 `PARSE_ENDPOINT`、`PARSE_MODEL`，需要认证时配置 `PARSE_API_KEY`。Helm 对应 `parseEndpoint`、`parseModel`、`parseApiKey`。仅使用支持[版面区域输出](docs/architecture.md#page-reader)的服务。PDF 页面和 Office 内嵌图片会发送到该地址。未配置时禁止上传 PDF，跳过内嵌图片。普通文本的向量化仍使用已配置的向量服务。

> **从 v0.3.6 升级至 v0.3.7** 先备份目录数据库，使用同一版本的迁移任务、后端、接入服务和 Web。确认 Alembic 已从 `a6c1e9d4f203` 依次升级到 `a31e7af2eb4b` 和 `11c7b8ff42d2`，新增列注释摘要和属性说明草稿两张表。升级不会自动重写历史说明。已有数据源需重新接入以记录可核对的列注释。接入和编译可能调用模型，请先评估开销。
>
> **如何核对说明** 在业务术语中打开列属性。若业务说明为空且来源可核实，页面会标出“来源注释”。有生成稿时请核对角色、单位和限定条件，确认无误再采用。采用只更新属性说明，不会自动认证。检索默认优先采用已认证说明。如需保持只读列说明的检索方式，可显式设置 `TEXT_TO_SQL_REACT_ATTRIBUTE_DESCRIPTIONS=false`。
>
> **从更早版本升级** v0.3.6 的迁移增加了字段值说明、补充资料处理记录及 Slack 频道访问范围。升级时一并同步 Prisma 结构。重新编译前请评估宽表分批和关联校验的模型与数据库开销。模型导入要求每个列属性只对应一个物理列。
>
> **可选功能** 在「设置 → 功能管理」中开启“编译补充资料”前，先审查实例共享的补充资料，避免将提示词指令当作业务定义。启用“从 Slack 频道学习”需要先启用会话记忆。详见[接入说明](docs/slack/README.md)。未配置 Vault 时令牌将明文存入数据库，建议先配置 Vault。两项功能默认关闭。
>
> **会话记忆升级** 如果之前只开启了“从站内对话建立记忆”，请同时开启“会话记忆”才能继续生成记忆。原有的 `CONVERSATION_VERIFY_ENABLED` 设置已停用。开启记忆后，构建时会自动对照原始对话核实关系，可能增加模型调用。
>
> **Compose 变更** 新安装必须填写下方示例中的凭据。升级时保留原有密码和共享密钥，并核对依赖内部端口的外部脚本。

> **v0.3.5 升级说明** 先备份目录数据库，随应用执行两步迁移，新增样例完整性标记和复合外键约束记录。旧样例默认按未证实完整处理。升级后重新接入数据源才能采集新增信息。PostgreSQL 连接可在测试成功后[选择要接入的模式](docs/connections.md#在界面中添加连接)。
>
> **历史接口** v0.3.7 及更早版本的 `/api/conversation-uploads` 已在 v0.3.8 由统一文件接口替代。
>
> **可选配置** 接入服务启动时执行一次接入，随后按 `INGEST_INTERVAL_HOURS` 设置的整小时数运行，默认 24，范围 1–8784。单次模型调用的 `LLM_INVOKE_TIMEOUT_S` 默认为 120 秒，必须为正整数。语义编译的 `SEMANTIC_LLM_MAX_INFLIGHT` 默认为 6。若设置了更低的正整数进程上限 `LLM_MAX_INFLIGHT`，编译也遵守此上限。

> **v0.3.4 升级说明** 编辑已有连接并更改服务器设置或用户名时，请重新输入已保存的凭据。默认镜像不含通用 ODBC 驱动，使用前请按[连接指南](docs/connections.md#通用-odbc)构建自定义镜像，并为后端和接入服务配置同一套驱动与数据源。功能管理新增“从列描述提取样例值”，默认关闭，开启后保留原始描述。

> **v0.3.3 接口兼容性** 以前直接转发企业单点登录 ID 令牌的程序需要迁移。在用户菜单创建 [SemaNexus API 令牌](./docs/authentication.md)，通过 `x-api-key` 或 `Authorization: Bearer` 发送。MCP 客户端请重新完成 OAuth 授权。浏览器单点登录仍可使用。启用按用户身份访问的 Databricks 连接还需要该用户关联的有效登录凭据。升级时同步更新 Web 与后端，旧网关可能无法在管理操作时传递调用人身份。
>
> **数据接入成本** 开启不同值探测后，取满样本且看似唯一的可比较列会在同一次全表查询中复核。大表可能需要额外扫描，请在低峰期评估。首次接入 PostgreSQL 时会读取表和列注释，请先检查注释中是否包含不宜进入语义目录的信息。

> **从旧版本升级前**，请确认 Web、后端和数据接入服务使用同一个非空 `AUTH_SECRET`。Compose 保留已有 .env 中的随机密钥，Helm 保留已有 Secret。若以前使用示例密钥，请生成新密钥并安排用户重新登录。三个服务一起升级，避免新旧版本混用。外部脚本请通过 Web 地址调用公开 API，直接请求内部业务接口会收到 401。健康检查可用并不能证明密钥一致，升级后请登录并打开探索页、查询数据源列表和试问一道已知答案的问题。

[四个制品](#四个制品) · [单机安装](#单机安装) · [集群安装](#集群安装) · [首次使用](#首次使用) · [接入智能体](#接入智能体) · [排错](#排错) · [English](#english)

## 四个制品

**第一次试用，只有一台电脑或服务器**，选择 [Docker Compose](#单机安装)。**已有 Kubernetes 集群**，选择 [Helm](#集群安装)。两种方式任选其一，都能从浏览器使用问数功能。如果已经能登录 SemaNexus，只想让智能体访问它，直接看 [MCP](#接入智能体)。

| 发布的制品 | 做什么 | 怎样用 |
| --- | --- | --- |
| `semanexus-server` | 后端负责语义管理和问数，接入服务读取数据结构。二者使用同一镜像，分别监听 3001、3002。数据库迁移也使用这份镜像。 | Compose 或 Helm 分别启动这些任务。只启动一个 server 容器无法打开网页。 |
| `semanexus-web` | 提供登录、数据源管理、语义编译和问数页面，负责将请求送到后端。还包含前端数据库迁移脚本。 | 安装后用浏览器打开 3000 端口。用户和智能体登录都需要它。 |
| `semanexus-mcp` | 可选的只读访问服务，让支持 MCP 的智能体在登录授权后查询数据。 | 单独运行，客户端连接 `/mcp`。仅使用网页时可以跳过。 |
| `charts/semanexus` | Helm 安装包，告诉 Kubernetes 怎样创建数据库、迁移任务、后端、数据接入和前端。 | 用 `helm install` 安装。包里已写好正式镜像地址，不包含 MCP 服务。 |

[正式版 v0.3.9](https://github.com/CalmBuilder/SemaNexus/releases/tag/v0.3.9) 的三个应用镜像均提供 Linux AMD64 和 ARM64 版本。**镜像使用 `0.3.9`，Helm 安装包使用 `0.3.9`**。以下命令仅用于单独下载或预拉取，执行后不会启动服务。按需选择即可。

```bash
docker pull ghcr.io/calmbuilder/semanexus-server:0.3.9
docker pull ghcr.io/calmbuilder/semanexus-web:0.3.9
docker pull ghcr.io/calmbuilder/semanexus-mcp:0.3.9
helm pull oci://ghcr.io/calmbuilder/charts/semanexus --version 0.3.9
```


## 安装前准备

- 以下命令在 Bash 中执行，面向空白环境。已有实例请先看[升级注意事项](#升级注意事项)。本机演示使用 `http://localhost:3000`，远程访问要将应用地址改为浏览器实际使用的地址，包括协议和端口。
- 准备一个管理员邮箱和强密码。系统关闭自助注册，首次安装会创建管理员。不同服务使用不同密码，可用 `openssl rand -hex 24` 分别生成。请妥善保管配置文件，不要提交到 Git。
- 首次登录可先不连接业务库。要使用语义编译和问数，请准备对话模型和向量模型的接口地址、密钥、模型 ID，并确认向量维度。下文示例假设两种模型共用密钥。将示例中的占位值换成真实值。若先做启动检查，请删去示例中的模型配置行，之后补齐并更新服务。
- 主机或集群需能从 GHCR 拉取应用镜像，并能下载 PostgreSQL 等依赖镜像。

## 单机安装

准备 Git、Docker 和 Docker Compose v2。请在空闲、可信的主机上操作，检查 3000、3001、3002、5050 和 5432 端口。默认 Compose 只将网页端口 3000 绑定到所有网卡，其他端口仅绑定到 `127.0.0.1`。

### 1. 获取启动文件

```bash
git clone --depth 1 --branch v0.3.9 https://github.com/CalmBuilder/SemaNexus.git semanexus-039
cd semanexus-039
cp docs/compose.ghcr.yaml compose.ghcr.yaml
umask 077
touch .env
chmod 600 .env
```

保留原版本的 `docker-compose.yml`。随版本提供的[镜像配置](./docs/compose.ghcr.yaml)只替换五个服务和任务的镜像地址。后续命令都在此目录执行。

### 2. 编辑 .env

用编辑器将以下内容写入 `.env`。`AUTH_SECRET` 用 `openssl rand -hex 32` 生成，重启和升级时保留同一个值。如果使用自己的邮箱，请替换下方的示例邮箱。首次安装先将 `CONNECTION_STRINGS` 留空。

```dotenv
POSTGRES_USER=semanexus
POSTGRES_DATABASE=semanexus
POSTGRES_PORT=5432
POSTGRES_PASSWORD=填写数据库密码
PGADMIN_EMAIL=admin@example.org
PGADMIN_PASSWORD=填写数据库管理工具密码
APP_URL=http://localhost:3000
AUTH_SECRET=填写生成的随机串
SEMANEXUS_ADMIN_EMAIL=admin@example.org
SEMANEXUS_ADMIN_PASSWORD=填写管理员密码
CONNECTION_STRINGS=
DEFAULT_MODELS_ENDPOINT=https://your-provider.example/v1
DEFAULT_MODELS_API_KEY=填写密钥
DEFAULT_MODELS_MODEL=填写对话模型ID
EMBED_ENDPOINT=https://your-provider.example/v1
EMBED_API_KEY=填写密钥
EMBED_MODEL=填写向量模型ID
EMBED_DIMENSIONS=2048
```

### 3. 启动和检查

```bash
docker compose -f docker-compose.yml -f compose.ghcr.yaml config --images
docker compose -f docker-compose.yml -f compose.ghcr.yaml up -d --no-build
docker compose -f docker-compose.yml -f compose.ghcr.yaml ps -a
```

第一条输出应包含 `ghcr.io/calmbuilder/semanexus-server:0.3.9` 和 `ghcr.io/calmbuilder/semanexus-web:0.3.9`。启动时自动拉取缺少的镜像。`semanexus-migrate` 和 `frontend-migrate` 完成后退出码为 0 属于正常情况。其余服务应保持运行。继续看[首次使用](#首次使用)。

暂停时运行 `docker compose -f docker-compose.yml -f compose.ghcr.yaml stop`。恢复或修改配置后，重新执行上面的 `up -d --no-build` 命令。不要使用 `down -v`，它会删除数据卷。

## 集群安装

准备已连接目标集群的 kubectl 和 Helm 3。先确认集群、存储类和可用容量。默认 PostgreSQL 需要一个 5 GiB 的可写持久卷。没有默认存储类时，请在配置中指定 `postgres.persistence.storageClassName` 或事先提供匹配的卷。

```bash
kubectl config current-context
kubectl get storageclass
mkdir -p "$HOME/semanexus-039-helm"
cd "$HOME/semanexus-039-helm"
umask 077
helm pull oci://ghcr.io/calmbuilder/charts/semanexus --version 0.3.9
helm show chart ./semanexus-0.3.9.tgz
touch values.yaml
chmod 600 values.yaml
```

用编辑器填写 `values.yaml`。这里关闭可选的 pgAdmin。Helm 自动生成登录签名密钥，升级时会沿用。这个示例使用发布的压缩包，源码目录里的 Chart 默认镜像地址不同。

```yaml
postgresPassword: "填写数据库密码"
adminEmail: "admin@example.org"
adminPassword: "填写管理员密码"
appUrl: "http://localhost:3000"
pgadmin:
  enabled: false
defaultModelsEndpoint: "https://your-provider.example/v1"
defaultModelsApiKey: "填写共享密钥"
defaultModelsModel: "填写对话模型ID"
embedEndpoint: "https://your-provider.example/v1"
embedModel: "填写向量模型ID"
embedDimensions: "2048"
```

检查配置并安装到独立的 `semanexus` 命名空间。先确认该命名空间没有同名服务或旧数据库。

```bash
helm template semanexus ./semanexus-0.3.9.tgz -n semanexus -f values.yaml >/dev/null
helm install semanexus ./semanexus-0.3.9.tgz -n semanexus --create-namespace -f values.yaml --wait --wait-for-jobs --timeout 8m
kubectl -n semanexus get pods,jobs,pvc
kubectl -n semanexus port-forward svc/frontend 3000:3000
```

预期看到 PostgreSQL 的 PVC 为 `Bound`、迁移任务完成、应用 Pod 就绪。最后一条命令保持运行，在同一台电脑上打开网页。按 Ctrl+C 只会停止端口转发。正式对外提供服务时请配置 HTTPS 入口并同步修改 `appUrl`。

## 首次使用

1. 在另一个终端执行下面两条命令。第一条检查网页服务，第二条检查登录授权信息。预期都返回 HTTP 200。
2. 打开 <http://localhost:3000>，用安装时填写的管理员邮箱和密码登录。它们与 PostgreSQL 和 pgAdmin 的账号分开。
3. 在数据源管理页按[连接说明](./docs/connections.md)添加一个只读测试库。数据库地址要能从容器或集群访问，容器里的 `localhost` 指向容器自身。先确认能看到预期的表和列。
4. 确认模型配置后再执行语义编译。对话模型负责生成描述和问答，向量模型用于检索，两者通常使用不同的模型 ID。将示例中的 2048 改成实际输出维度，接入和查询要保持一致。编译可能向模型服务发送业务元数据并产生费用。
5. 先选一张已知行数的表，检查生成的中文表描述、术语和字段含义。例如，对订单表提问“订单表共有多少条记录？”，核对回答、生成的 SQL 和同条件下的 `COUNT(*)`。能登录只说明 Web 可用。

```bash
curl -sS -o /dev/null -w '%{http_code}\n' http://localhost:3000/api/health
curl -sS -o /dev/null -w '%{http_code}\n' http://localhost:3000/.well-known/oauth-authorization-server
```

## 接入智能体

仅在需要连接 MCP 客户端时执行。以下示例适用于 Linux Docker 主机，Web 应用或上面的端口转发已在这台主机监听 3000 端口。使用主机网络让容器能访问该地址，并把 MCP 限制在本机。

```bash
docker run -d --name semanexus-mcp --network host \
  -e SEMANEXUS_API_URL=http://localhost:3000 \
  -e SEMANEXUS_MCP_HOST=127.0.0.1 \
  ghcr.io/calmbuilder/semanexus-mcp:0.3.9
curl -sS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:3003/mcp
```

等待几秒再检查。未登录请求预期返回 `401`。在同机客户端选择 HTTP，填写 `http://localhost:3003/mcp`，按提示在浏览器登录授权，再尝试列出可见数据源。客户端配置格式和远程部署见 [MCP 使用说明](./docs/mcp.md)。远程访问需同时核对 Web 对外地址、MCP 公开地址和授权回调，不要直接将本机示例暴露到公网。

## 排错

| 现象 | 先检查什么 |
| --- | --- |
| `ImagePullBackOff` 或拉取失败 | 核对版本、镜像地址和节点网络。执行 `kubectl -n semanexus describe pod <Pod名称>` 看事件。 |
| 数据库一直 Pending | 执行 `kubectl -n semanexus describe pvc postgres-data`，确认有匹配的存储类和剩余空间。 |
| 迁移失败或页面打不开 | 单机查看 `docker compose -f docker-compose.yml -f compose.ghcr.yaml logs --tail 80 semanexus-migrate frontend-migrate`。集群查看 `kubectl -n semanexus get jobs`，再用 `kubectl -n semanexus logs job/<任务名>`。 |
| 登录失败或跳回登录页 | 核对浏览器地址与 `APP_URL` 或 `appUrl`，确认端口转发仍在运行。检查是否沿用了旧数据库的管理员账号。 |
| 能登录却无法问数 | 检查数据源连接、编译状态、模型服务地址、授权、模型 ID 和向量维度。不要把含密钥的配置或原始日志公开。 |

## 升级注意事项

先备份并验证数据库可恢复，保留原命名空间、Release 名称、数据库名、用户名、密码和登录密钥。旧版 `frontend.conversation_analytics` 缺少 `user_id` 时，Helm 前端迁移会清空该表的历史统计，保留会话表。Compose 在无法无损添加必填列时会停止。回退应用版本不会自动恢复数据库。

核对原 PostgreSQL StatefulSet 的 `app.kubernetes.io/name` 选择器，必要时通过 `nameOverride` 保持一致。旧前端依赖旧后端服务名时，先配置 `backend.compatibilityServiceName`，前端切换后再移除。使用 Vault 时保留原 `vaultKvMount` 和 `vaultAuthMount`，修改挂载路径不会搬迁密钥。完成迁移后才能启用 `vaultAllowMountChange`。更多选项见 [values.yaml](./helm/semanexus/values.yaml)。

已有同名实例并确认配置完整后，可在保存安装包和完整配置的目录执行以下命令。其他名称或命名空间请按原值替换。仅使用单机 Compose 的用户无需执行。

```bash
helm history semanexus -n semanexus
helm upgrade semanexus ./semanexus-0.3.9.tgz -n semanexus -f values.yaml --wait --wait-for-jobs --timeout 8m
```

## English

The [v0.3.9 release](https://github.com/CalmBuilder/SemaNexus/releases/tag/v0.3.9) provides Linux AMD64 and ARM64 images. The server image runs the API, ingestion and database migration in separate workloads. The web image serves the UI and runs the frontend migration. MCP is an optional read-only bridge for authenticated agents. The Helm chart installs the web and server workloads with PostgreSQL. Run MCP separately if needed.

- For one machine, follow the [Compose example](#单机安装). Use both Compose files and `--no-build`. Set unique passwords, generate a persistent `AUTH_SECRET` and restrict access to published ports.
- For Kubernetes, use the [chart and private values file](#集群安装). Keep the application images at `0.3.9`. Replace the example database password, admin credentials, chat and embedding settings. Set `appUrl` to the exact browser origin. Port-forward the frontend, sign in with the bootstrap account and follow the [first-use checks](#首次使用).
- Before upgrading, back up your database and retain the existing release, database identity, selectors and Vault mounts. Helm clears old frontend analytics rows if the table lacks `user_id`. Compose stops if adding that column would lose data. Neither policy clears conversation tables.
