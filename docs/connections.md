<!--
@Time    : 2026/12/02 11:44
@Author  : zhanglp8181
@File    : connections.md
@Software: PyCharm
SPDX-License-Identifier: Apache-2.0
-->

# 数据连接与凭据存储

[中文](#中文) · [English](#connections-and-credential-storage)

## 中文

SemaNexus 从两个位置读取源数据库连接，一是界面中添加的连接，二是 `CONNECTION_STRINGS` 环境变量。建议一个部署只使用其中一种方式，因为问答和数据接入选择连接的优先顺序不同。

- **问答**优先使用界面管理的连接；没有界面连接时，回退到 `CONNECTION_STRINGS`。
- **数据接入**在 `CONNECTION_STRINGS` 非空时使用该变量，只有为空时才读取界面管理的连接。

### 在界面中添加连接

在「设置 → 连接」中添加连接。也可以先调用 `POST /api/connections/test`，再调用 `POST /api/connections`；操作需要 `connection:manage` 权限。

可根据连接器支持情况限制采集范围，包括模式（schema）允许列表、`table_allow_regex` 和 `table_deny_regex`。这些过滤条件在目录抽取时应用，拒绝规则优先；表名不带限定前缀，匹配区分大小写。

凭据的保存位置取决于是否配置 Vault。

- **未配置 Vault。**完整连接对象（包括密码）序列化为 JSON，以未加密形式保存在 Postgres 的目录记录中。
- **配置 Vault。**凭据写入 Vault，以数据库名称作为查找键；目录记录不保存凭据。

### `CONNECTION_STRINGS`

`CONNECTION_STRINGS` 是部署时提供的连接 URL 列表，用逗号或换行分隔。Docker Compose 使用 `.env`；Helm 可使用 `--set connectionStrings=...`。该变量不携带界面连接对象中的通用模式和表过滤字段；部分连接器支持在 URL 中指定范围，例如 BigQuery 的 `schema` 和 `dataset` 参数。调用 `GET /api/connections/source` 可查看该变量是否已设置。

URL 的协议决定使用的连接器。

| 数据库 | URL 协议 | 可在界面中添加 |
| --- | --- | :---: |
| PostgreSQL | `postgresql://`、`postgres://` | 是 |
| MySQL | `mysql://` | 是 |
| Oracle Database | `oracle://` | 是 |
| Microsoft Fabric | `fabric://` | 是 |
| Databricks | `databricks://` | 是 |
| Snowflake | `snowflake://` | 是 |
| ClickHouse | `clickhouse://` | 是 |
| Trino | `trino://` | 是 |
| BigQuery | `bigquery://` | 是 |
| Apache Kyuubi | `kyuubi://` | 是 |
| HeavyDB | `heavydb://` | 是 |
| DuckDB | `duckdb://` | 否 |
| SQLite | `sqlite://` | 否 |

连接器注册表位于 [`semanexus/connectors/registry.py`](../semanexus/connectors/registry.py)。

#### BigQuery

BigQuery 连接指定计费项目，数据集对应模式。当前界面支持 BigQuery 连接表单，可填写连接名称、计费项目、数据集和可选处理区域。认证可选服务账号 JSON 密钥，或使用后端进程、容器或 Pod 的应用默认凭据（ADC）。使用服务账号时，可在 `credentials_json` 中提供密钥；该账号需要项目上的 **BigQuery Data Viewer** 和 **BigQuery Job User** 权限。

`CONNECTION_STRINGS` 也可直接包含 URL 安全的 Base64 JSON 密钥、指向密钥文件，或省略凭据以使用 ADC。

```text
bigquery://my-project?location=US&credentials=<URL-safe base64 JSON key>
bigquery://my-project?schema=analytics&credentials_file=/secrets/sa.json
```

如果需要查询其他项目中的数据集，例如 `bigquery-public-data`，可在连接中指定完整的 `project.dataset` 数据集名称。界面和 API 的 `datasets` 字段，以及连接 URL 的重复 `dataset=` 参数均支持这一方式。查询任务计费到指定的计费项目；生成的 SQL 中 `dataset.table` 会解析到该数据集所属项目。以下是 URL 示例。

```text
bigquery://my-billing-project/austin?dataset=bigquery-public-data.austin_311&dataset=bigquery-public-data.austin_crime
```

每个查询任务默认最多计费 40 GiB；可通过 `maximum_bytes_billed=` 覆盖上限。数据剖析查询超过上限时会失败且不产生该次查询费用，对应列不会完成剖析。只有设置 `location` 时才会从 `JOBS_BY_PROJECT` 读取查询历史，并且需要 `bigquery.jobs.listAll` 权限。

下方保留的英文历史说明中，“没有 BigQuery 界面表单”和“只有连接 URL 支持跨项目数据集”已过时。当前行为以 [前端连接字段](../frontend/enums/connection.ts)和[连接字符串转换代码](../semanexus/connectors/connection_string_factory.py)为准。

##### 回退到不支持 BigQuery 的版本

没有 BigQuery 连接器的版本无法加载 `bigquery` 连接；只要有一个连接无法加载，该版本就可能无法加载任何连接。降级前请完成以下操作。

1. 对每个通过 API 保存的 BigQuery 连接调用 `DELETE /api/connections/{database_name}`。该操作也会删除由此连接采集的目录数据。
2. 从 `CONNECTION_STRINGS` 中移除所有 `bigquery://` 条目。

重新升级后，可重新创建连接并重新采集。

### Oracle Database 与 Microsoft Fabric

Oracle 连接使用 `oracle://user:password@host:1521/service_name`，其中路径是服务名而非 SID。驱动采用 thin 模式，无需安装 Oracle Instant Client；要求 Oracle Database 12.1 或更高版本。默认只采集连接用户自己的模式。设置 `protocol=tcps` 后会校验证书，也可配置 CA 证书和服务器证书 DN；验证失败不会自动降级为明文连接。应使用只有读取权限的账号。

Fabric 连接使用 `fabric://client_id:client_secret@<workspace>.datawarehouse.fabric.microsoft.com/warehouse?tenant_id=tenant_id`，支持仓库和湖仓 SQL 终结点。Fabric 的 Python 驱动是可选依赖：源码环境运行 `uv sync --extra fabric`，容器构建设置 `WITH_FABRIC=true`；还必须在后端和接入服务所在环境分别安装 Microsoft ODBC Driver 18。连接测试只检查后端环境，仍应通过实际接入验证接入服务的驱动与凭据。

Fabric 查询历史默认关闭。启用后，历史可能包含其他用户的 SQL 与敏感字面值，系统会保存它们并用于向量化；模式和表过滤条件不限制查询历史。关闭选项不会删除已保存的历史；配置更改只影响之后开始的接入。有关权限、认证、TLS 和降级处理，参见下方英文说明。

### Vault

Vault 默认关闭。只有以下四项均已设置时才会启用。

- `VAULT_ADDR`
- `VAULT_NAMESPACE`
- `VAULT_ROLE_ID`
- `VAULT_SECRET_ID`

`VAULT_AUTH_MOUNT` 和 `VAULT_KV_MOUNT` 可选，用于覆盖默认挂载配置。只配置其中部分必填项时，系统会发出警告并忽略不完整的 Vault 配置，凭据将回退为明文保存在 Postgres。

# Connections and credential storage

> **Current BigQuery behavior:** The preserved English text below predates the
> BigQuery UI form and `datasets` support. The current UI and API support
> service-account keys or ADC and can configure cross-project datasets; see the
> Chinese section above and the linked implementation for the current behavior.
> Although `CONNECTION_STRINGS` does not carry the UI's general filters, some
> connector URL parameters, including BigQuery `schema` and `dataset`, do
> restrict scope.

SemaNexus reads source databases from two places: connections added in the
UI, and the `CONNECTION_STRINGS` environment variable. Use one per deployment,
because the two code paths order them differently:

- **Answering questions** uses UI-managed connections when any exist, and falls
  back to `CONNECTION_STRINGS`.
- **Ingestion** uses `CONNECTION_STRINGS` whenever it's set, and reads
  UI-managed connections only when it's empty.

## Connections added in the UI

Add connections under **Settings → Connections**, or through the API
(`POST /api/connections/test`, then `POST /api/connections`; permission
`connection:manage`).

Each connection can be scoped with a schema allowlist plus
`table_allow_regex` / `table_deny_regex`, applied at catalog extraction. Deny
wins, and names are unqualified and case-sensitive.

Where the credentials live depends on whether Vault is configured:

- **Without Vault.** The full connection object, password included, is
  serialized to JSON and stored unencrypted on the catalog's database row in
  Postgres.
- **With Vault.** Credentials are written to Vault, keyed by database name, and
  the catalog row stores none. The database name is the lookup key.

## `CONNECTION_STRINGS`

A comma- or newline-separated list of connection URLs supplied at deploy time
(`.env` for Docker Compose, `--set connectionStrings=...` for Helm). It carries
no schema or table filters. `GET /api/connections/source` reports whether it is set.

The URL scheme selects the connector:

| Engine        | Scheme                      | Add in the UI |
| ------------- | --------------------------- | :-----------: |
| PostgreSQL    | `postgresql://`, `postgres://` | yes        |
| MySQL         | `mysql://`                  | yes           |
| Oracle Database | `oracle://`               | yes           |
| Microsoft Fabric | `fabric://`               | yes           |
| Databricks    | `databricks://`             | yes           |
| Snowflake     | `snowflake://`              | yes           |
| ClickHouse    | `clickhouse://`             | yes           |
| Trino         | `trino://`                  | yes           |
| BigQuery      | `bigquery://`               | yes           |
| Apache Kyuubi | `kyuubi://`                 | yes           |
| HeavyDB       | `heavydb://`                | yes           |
| DuckDB        | `duckdb://`                 | no            |
| SQLite        | `sqlite://`                 | no            |

The registry lives in
[`semanexus/connectors/registry.py`](../semanexus/connectors/registry.py).

### BigQuery

A BigQuery connection binds one project, and its datasets are the schemas.
There is no UI form for it yet. A connection saved through
`POST /api/connections` (`type: bigquery`) must carry a service-account JSON
key in `credentials_json`; the account needs **BigQuery Data Viewer** and
**BigQuery Job User** on the project. A `CONNECTION_STRINGS` URL can instead
point at a key file, or omit credentials and run as the pod's Application
Default Credentials:

```text
bigquery://my-project?location=US&credentials=<URL-safe base64 JSON key>
bigquery://my-project?schema=analytics&credentials_file=/secrets/sa.json
```

To query datasets that live in another project (public datasets such as
`bigquery-public-data`, say), give the connection a name in the path and list
its datasets. Jobs are billed to the host project, and `dataset.table` in
generated SQL resolves to the dataset's own project. Only a `CONNECTION_STRINGS`
URL can do this: a connection saved through the API has no `dataset=`
parameters and reads only its own project's datasets.

```text
bigquery://my-billing-project/austin?dataset=bigquery-public-data.austin_311&dataset=bigquery-public-data.austin_crime
```

Every query job is capped at 40 GiB billed (`maximum_bytes_billed=` overrides
it); a profiling query over the cap fails without being billed, and that column
is left unprofiled. Query history is read from `JOBS_BY_PROJECT` only when
`location` is set, and needs `bigquery.jobs.listAll`.

#### Rolling back to a release without BigQuery

A release without the BigQuery connector cannot load a `bigquery` connection,
and one connection it cannot load leaves it with none at all. Before
downgrading:

1. Delete every BigQuery connection saved through the API with
   `DELETE /api/connections/{database_name}`. This also removes the catalog
   ingested from it.
2. Remove any `bigquery://` entries from `CONNECTION_STRINGS`.

After upgrading again, recreate the connections and re-ingest them.

### Microsoft Fabric

The `fabric` connector reads a Fabric Warehouse or a Lakehouse SQL analytics
endpoint. Each connection names one warehouse or lakehouse. The connector runs
read-only `SELECT` and `WITH` queries. Use `TOP` or `OFFSET/FETCH` for row
limits. The connector rejects `LIMIT` before sending a query.

#### Driver prerequisite

Install the optional Python dependencies with `uv sync --extra fabric`.
For containers, build with `docker build --build-arg WITH_FABRIC=true .`.
For Compose, set `WITH_FABRIC=true` in `.env` before running
`docker compose up -d --build`.

These commands install `pyodbc` and `azure-identity`. Install Microsoft's
ODBC Driver 18 for SQL Server separately in every API and ingestion runtime.
The repository does not bundle or install the driver. Follow Microsoft's
[driver installation guide](https://learn.microsoft.com/sql/connect/odbc/linux-mac/installing-the-microsoft-odbc-driver-for-sql-server).

Connection Test checks the API runtime. Run an ingestion to verify the driver
and credentials in the ingestion runtime too.

#### Connection fields

In the UI, choose Microsoft Fabric. Enter the SQL endpoint host, warehouse or
lakehouse name, client ID, client secret, and tenant ID. Copy the host from the
item's SQL connection string setting. The port defaults to 1433. You can enter
a schema or select schemas after testing the connection.

```text
fabric://<client_id>:<client_secret>@<workspace>.datawarehouse.fabric.microsoft.com[:1433]/<warehouse_or_lakehouse>?tenant_id=<tenant_id>
```

URL-encode the client secret. Connections use TLS with `Encrypt=yes`.
The optional `driver` parameter defaults to `ODBC Driver 18 for SQL Server`.
The optional `login_timeout` parameter sets the login timeout in seconds.
Query timeouts cover lock waits and statement execution. Authentication and
connection setup have separate timeouts and can extend the call. The connector
deducts their elapsed time before submitting a query or retry.

A schema allowlist selects exact names first. If no exact name exists, it
matches without regard to case. Fabric can have distinct `Sales` and `sales`
schemas. The connector preserves the names returned by Fabric.

#### Authentication

Fabric accepts Microsoft Entra ID identities. Both modes use a service principal
with a client ID and secret.

- `auth=token` is the default. The connector obtains an Entra token through
  `azure-identity` and passes it to ODBC. This mode requires `tenant_id`.
  Leave Fetch Entra Token in Process checked in the UI.
- `auth=service_principal` lets the ODBC driver sign in with
  `Authentication=ActiveDirectoryServicePrincipal`. This mode does not require
  `tenant_id`. Uncheck Fetch Entra Token in Process to select it.

For structured API connections, `token_auth` defaults to `true`. Set it to
`false` to use driver sign-in.

#### Permissions

Give the service principal the Viewer workspace role, or share the warehouse or
lakehouse with it and grant ReadData access through the SQL endpoint. Grant
`SELECT` on any objects restricted by T-SQL permissions. A Fabric administrator
must enable service-principal access in the tenant settings.

Reading view SQL requires `VIEW DEFINITION` on the view or an enclosing scope.
Read access alone does not expose `sys.sql_modules.definition`. See Microsoft's
[definition permissions](https://learn.microsoft.com/sql/t-sql/functions/object-definition-transact-sql?view=fabric).
The connector returns view definitions, but catalog ingestion does not yet
retain that SQL.

#### Query history

Query-history ingestion is disabled by default. To enable it, check Ingest Query
History in the UI, set `"include_query_history": true` in the structured API
connection, or append `&include_query_history=true` to the URL.

The connector reads recent successful statements from
`queryinsights.exec_requests_history`. These can include other users' SQL and
sensitive literal values. The catalog stores this SQL and uses it in embeddings.
Schema and table filters do not restrict query history.

After changing this option, start an ingestion manually. An ingestion already
in progress keeps its original settings. Turning history off does not cancel
that ingestion or remove SQL and embeddings already stored.

Query Insights requires Contributor or higher. Under Viewer, ingestion logs
one warning and continues without history. Authentication and connection
failures still fail ingestion.

### Oracle

`oracle://user:password@host:1521/service_name`. The path is the **service
name** (not a SID), and it is the connection's database name. The connector
uses `python-oracledb` in thin mode, so no Oracle Instant Client is needed;
Oracle Database 12.1 or later is required.

Thin mode needs the account to have an 11g or 12c password verifier. An
account that only has the 10g one is refused with `DPY-3015`; resetting its
password on a database that allows the newer verifiers fixes that.

Add `?protocol=tcps` to connect over TLS, for example
`oracle://user:password@host:2484/service_name?protocol=tcps`. The server
certificate is always verified: it must chain to a trusted CA and name the
host. There is no option to skip verification, and a TLS connection that fails
it fails rather than falling back to plain TCP.

| Option | Meaning |
|---|---|
| `protocol` | `tcp` (the default) or `tcps`. |
| `ssl_ca` | Path to a PEM file of CAs to trust instead of the system store. |
| `ssl_ca_data` | The same CA as base64 PEM or DER bytes; what the connection form's upload sends. |
| `ssl_server_cert_dn` | Match the certificate subject against this DN instead of the host name. |

The `ssl_*` options need `protocol=tcps`, and an option the connector does not
recognise is an error, so a typo cannot leave a connection unencrypted.

`CONNECTION_STRINGS` splits entries at commas, so percent-encode the commas in a
DN, and its `=` signs with them:

```
oracle://user:password@host:2484/service_name?protocol=tcps&ssl_server_cert_dn=CN%3Ddb.example.com%2CO%3DExample
```
Autonomous Database works over one-way TLS with no CA option once its network
access list allows the host. Mutual TLS (a client wallet) is not supported yet.

Without a schema allowlist only the connecting user's own schema is ingested.
Pick other schemas in the UI to ingest them instead; the account needs `SELECT`
on their tables, and reads metadata from the `ALL_*` dictionary views, so no
DBA privileges are needed. Query history is not collected.

Connect with an account that has only `SELECT` grants. The agent sends only
`SELECT` and `WITH` queries, but a query can call any function the account can
execute, and a function declared `AUTONOMOUS_TRANSACTION` can write even from
inside a query. Only the account's grants rule that out.

#### Rolling back to a release without Oracle

A release without the Oracle connector cannot load an `oracle` connection, and
one connection it cannot load leaves it with none at all. Before downgrading:

1. Delete every Oracle connection saved through the API with
   `DELETE /api/connections/{database_name}`. This also removes the catalog
   ingested from it.
2. Remove any `oracle://` entries from `CONNECTION_STRINGS`.

After upgrading again, recreate the connections and re-ingest them.

## Vault

Vault is off by default. It turns on only when all four of these are set:

- `VAULT_ADDR`
- `VAULT_NAMESPACE`
- `VAULT_ROLE_ID`
- `VAULT_SECRET_ID`

`VAULT_AUTH_MOUNT` and `VAULT_KV_MOUNT` are optional overrides. A partial
configuration is ignored with a warning, and credentials fall back to plaintext
storage in Postgres.
