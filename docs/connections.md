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

## Vault

Vault is off by default. It turns on only when all four of these are set:

- `VAULT_ADDR`
- `VAULT_NAMESPACE`
- `VAULT_ROLE_ID`
- `VAULT_SECRET_ID`

`VAULT_AUTH_MOUNT` and `VAULT_KV_MOUNT` are optional overrides. A partial
configuration is ignored with a warning, and credentials fall back to plaintext
storage in Postgres.
