<!--
@Time    : 2026/12/02 11:44
@Author  : zhanglp8181
@File    : architecture.md
@Software: PyCharm
SPDX-License-Identifier: Apache-2.0
-->

# SemaNexus 架构

本文列出 SemaNexus 生成本体和回答问题的各个步骤，包括每一步的作用、是否调用模型、是否默认运行，以及由什么设置控制。[README](../README.md#how-it-works) 提供简要说明。

[模型](../README.md#models)包含四种常规角色：`REASONING`、`NON_REASONING`、`EMBED` 和 `RERANK`。下文的“LLM”会说明该步骤使用前两种角色中的哪一种。

- [服务](#服务)
- [生成本体](#生成本体)
- [回答问题](#回答问题)
- [设置](#设置)
- [English](#english)

## 服务

```mermaid
flowchart LR
  subgraph clients["客户端"]
    direction TB
    ui["浏览器：Web 界面"]
    rest["脚本：使用 API 令牌的 REST API"]
    mcpc["MCP 客户端：Cursor、Claude Desktop、各类智能体"]
  end
  mcp["MCP 服务：只读工具（FastMCP，端口 3003）"]
  fe["Web 应用、身份认证、API 网关（Next.js，端口 3000）"]
  subgraph private["内部网络"]
    direction TB
    be["后端：Text-to-SQL 智能体、目录和本体 API（FastAPI，端口 3001）"]
    ing["数据摄取与语义编译（FastAPI，端口 3002）"]
    pg[("Postgres + pgvector：应用数据、目录、本体和嵌入向量")]
  end
  src[("源数据库：16 种连接器")]
  models["模型端点：兼容 OpenAI 的接口（推理、非推理、嵌入、重排）"]
  vault["Vault（可选）：连接凭据"]
  kumo["KumoRFM（可选）：预测"]
  ui --> fe
  rest --> fe
  mcpc --> mcp
  mcp -- "公共 API" --> fe
  fe --> be
  fe -- "用户、会话、设置" --> pg
  be -- "触发摄取和编译" --> ing
  be --> pg
  ing --> pg
  be -- "执行 SQL" --> src
  ing -- "读取模式和样本值" --> src
  be --> models
  ing --> models
  be -.-> vault
  ing -.-> vault
  be -.-> kumo
```

| 来源 | 目标 | 用途 |
| --- | --- | --- |
| 浏览器、REST 脚本 | Web 应用（3000） | 所有客户端流量通过此处，使用 Better Auth 会话或 API 令牌认证 |
| MCP 服务（3003） | Web 应用（3000） | 以已登录用户身份调用公共 API（`SEMANEXUS_API_URL`） |
| Web 应用 | 后端（3001） | 代理 `/api/...` 并转发用户身份（`PYTHON_API_URL`） |
| Web 应用 | Postgres | 用户、会话和设置（Prisma 的 `frontend` 模式）；消息错误标记位于 `frontend_i18n` |
| 后端 | 摄取服务（3002） | 触发摄取、删除、重置和编译（`INGESTION_SERVICE_URL`） |
| 后端、摄取服务 | Postgres + pgvector | 目录、本体和嵌入向量（`public` 模式） |
| 后端、摄取服务 | 源数据库 | 回答查询；提取数据模式和样本值 |
| 后端、摄取服务 | 模型端点 | 执行下文所列的模型调用 |
| 后端、摄取服务 | Vault（可选） | 配置 Vault 后读取连接凭据（`VAULT_ADDR` 及相关变量） |
| 后端 | KumoRFM（可选） | 设置 `KUMO_RFM_API_URL` 后执行预测 |

MCP 服务不属于 Docker Compose 或 Helm Chart；请按 [docs/mcp.md](./mcp.md) 在部署环境旁单独运行。端口 3001 和 3002 应留在内部网络：Web 网关认证用户，后端和接入服务校验由共享 AUTH_SECRET 生成的服务凭据。

## 生成本体

```mermaid
flowchart TD
  subgraph inputs["输入"]
    direction LR
    i1[("模式、键、已声明的外键")]
    i2[("查询历史")]
  end
  subgraph ingest["目录摄取"]
    direction LR
    c1["SQL：提取表、列、键、视图、查询"] --> c2["规则 + LLM：识别 PII"] --> c3["EMBED：为表和列建立索引"]
  end
  subgraph pertable["语义编译：逐表处理"]
    direction LR
    p1["SQL：样本值、不同值、日期格式"] --> p2["LLM：候选外键、关联表"] --> p3["LLM：列描述、术语、同义词"]
  end
  subgraph cross["语义编译：跨表处理"]
    direction LR
    x0["规则：将同一模式的副本分入术语族"] --> x1["EMBED + LLM：语义外键，并用数据验证"] --> x2["LLM：挂接尚未关联的外键列"] --> x3["LLM：从查询历史提取 SQL 属性"] --> x4["LLM + RERANK：桥接表的 SQL 属性"] --> x5["LLM：描述列属性"]
  end
  subgraph output["输出"]
    direction LR
    o1[("本体和嵌入向量：Postgres + pgvector")] --> o2["认证：用问题测试、完善并标记为已认证（界面或 REST）"]
    o1 <--> o3["导入或导出：Ossie YAML"]
  end
  inputs --> ingest --> pertable --> cross --> output
  output -. "保留人工修改，重试占位术语并编译新表" .-> pertable
  classDef model fill:#e5eef4,stroke:#225675,color:#111
  classDef det fill:#f2f2f2,stroke:#777,color:#111
  classDef optional stroke-dasharray:5 5
  class c2,c3,p2,p3,x1,x2,x3,x4,x5 model
  class c1,p1,x0 det
  class c2 optional
```

蓝色表示调用模型；灰色表示确定性操作（SQL 或规则）；虚线表示默认关闭或可选。

目录摄取由摄取服务在启动时、之后每 24 小时，以及每次新增连接时运行。语义编译默认关闭；管理员在**设置 → 语义编译**中启用后，它会在启动时、之后每 24 小时及按需运行。每次编译先尝试修复未被人工修改的占位术语，再处理尚无术语的表。设置页会显示仍使用占位内容的术语数量。

### 输入

| 输入 | 来源 | 必需 |
| --- | --- | --- |
| 表、列、视图、主键、已声明的外键 | 各连接 | 是 |
| 表和列说明 | 根据连接器和读取权限，首次接入可采集 PostgreSQL、DuckDB、MySQL、Snowflake、ClickHouse 的注释及 BigQuery 表说明。后续接入保留已有编辑。列类型或可空性变化时，空白列说明仍可从来源补齐。 | 否 |
| 查询历史 | 由连接器读取，前提是数据库提供该信息（例如 Snowflake 的 `QUERY_HISTORY`） | 否 |
| 自定义分析（保存的 SQL） | 在界面或 API 中创建，或通过导入获得 | 否 |
| 既有本体和语义模型 | **设置 → 导入/导出**（Ossie YAML） | 否 |

### 目录摄取

`semanexus/ingestion_service/ingest.py`（`run_ingest`）

| 步骤 | 类型 | 默认状态 | 控制方式 |
| --- | --- | --- | --- |
| 提取表、列、键、视图和查询历史 | SQL | 开启 | 连接（**设置 → 连接**或 `CONNECTION_STRINGS`） |
| 检测 PII 并为列打标签 | 先用规则，再由 `REASONING` LLM 处理规则无法判断的列 | 关闭 | **设置 → PII 设置** |
| 将表和列的嵌入向量写入 pgvector | `EMBED` | 开启 | `EMBED_*` |
| 重新应用标签规则（仅在编译关闭时） | 规则 | 存在规则时开启 | **设置 → 规则** |

### 逐表处理

`semanexus/semantic/visit_enter.py`（`process_table`），每次处理三张表。编译过程中的所有 LLM 调用均使用 `REASONING` 模型，并发请求由 `SEMANTIC_LLM_MAX_INFLIGHT` 限制，默认上限为 6。

| 步骤 | 类型 | 默认状态 | 控制方式 |
| --- | --- | --- | --- |
| 最多采样 1,000 行；样本值至少 95% 不同时将列标记为唯一（`distinct_ratio`）；保留疑似键列中排序最靠前的一部分不同值 | SQL | 开启 | 需要可用的实时连接 |
| 读取低基数列的不同值 | SQL | 开启 | **设置 → 语义编译 → 不同值扫描** |
| 标记全空列：对样本中全为空的候选列分批计数；只有整张表确认无值时才记录空列表，问数时可看到该事实 | SQL | 开启 | 受不同值扫描和列样本值设置控制；未确认时不标为空 |
| 根据采样值记录代码与名称的对应关系、疑似缺值标记和列名明确标注的单位。生成描述和问数时可参考这些线索 | 规则（`semantic/value_notes.py`） | 开启 | 采集列样本时计算，无需额外查询 |
| 从列说明提取示例值，保留原文。示例不视为完整取值集合 | LLM，与候选外键一起提取 | 关闭 | `DESCRIPTION_SAMPLE_VALUES_ENABLED`，开启时跳过仓库样例、不同值和键值探测 |
| 根据样本推断日期格式 | 规则（`semantic/date_format.py`） | 开启 | — |
| 查找候选外键，标记关联表 | LLM，与已声明的键合并（`semantic/fk_suggester.py`） | 开启 | — |
| 生成列描述 | LLM（`semantic/deterministic.py`） | 开启 | — |
| 先参考全表信息生成术语、描述和同义词，再分批为字段命名。遗漏项补问一次，仍无可用名称时保留列名并记录日志 | LLM（`semantic/term_extractor.py`） | 开启 | `TERM_COLUMN_BATCH_SIZE` 默认 40，`TERM_MAX_TOKENS` 默认 4096 |
| 生成术语的嵌入向量 | `EMBED`（`semantic/embed.py`） | 开启 | — |
| 根据各术语的列提出派生指标 SQL 属性 | LLM + 规则（`semantic/sql_attribute_extractor.py`） | 关闭 | `ENABLE_TABLE_SQL_ATTRIBUTES` |

### 跨表处理

`semanexus/semantic/compile.py`（`run_semantic_compilation`）

| 步骤 | 类型 | 默认状态 | 代码 |
| --- | --- | --- | --- |
| 将同一模式的多份表副本按名称前缀（`OLD_ROOMS`、`NEW_ROOMS`）分入术语族，使后续阶段能区分这些副本 | 规则（另用 `EMBED` 为变更的属性重建索引） | 开启 | `semantic/term_families.py`（`resolve_term_families`） |
| 优先使用已声明的键。样本只用于推荐候选。验证推断关联时，须找到匹配行，并确认目标键经相同转换后非空值不重复。验证超时的列留待后续编译重试 | `EMBED` + LLM + SQL | 默认开启关联验证，可用 `SEMANTIC_FK_VALIDATION_ENABLED` 控制 | `semantic/semantic_fk.py`（`resolve_semantic_fks`） |
| 在每组备选关联中选择一个默认连接 | LLM，失败时使用确定性回退 | 开启 | `select_semantic_fk_join_defaults` |
| 将未找到关联的外键列挂接到该表的术语，或挂接到为关联表新建的术语 | LLM + `EMBED` | 开启 | `semantic/unmatched_fks.py`（`attach_unmatched_fk_columns`） |
| 从查询历史中为每个术语最多提取 10 个表达式并建议 SQL 属性。使用频率排序尚未启用，因此取的是最先找到的 10 个，而不是使用最多的 10 个 | 解析（规则）+ LLM | 开启 | `semantic/sql_attribute_suggester.py` |
| 为桥接表生成 SQL 属性，由重排模型选择各属性所属的术语 | LLM + `RERANK` | 开启 | `semantic/bridge_tables.py` |
| 依据术语、列、样本、格式、两端外键及术语族，用一句话描述每个列属性 | LLM | 开启 | `semantic/attribute_descriptions.py`（`describe_column_attributes`） |
| 从补充词汇的名称和定义提取表、列注释及 SQL 属性草稿。注释与原描述分开保存。可从词汇跳到关联页面，单页移除注释不影响其他页面。最后一页移除后删除注释。每次编译开始时清理已删除资料的注释和 SQL 属性，以及已编辑资料的旧注释 | `EMBED` + LLM | 默认关闭提取，`SUPPLEMENT_DIGEST_ENABLED` 不影响清理 | `semantic/supplements.py` |
| 对目录和本体重新应用标签规则 | 规则 | 存在规则时开启 | `ingestion_service/semantic_scheduler.py` |

`RERANK` 仅用于桥接表步骤，回答问题时不会调用。

### 输出与认证

- 本体保存在 Postgres 中，包括术语、列属性、SQL 属性和语义外键；嵌入向量保存在 pgvector 中。
- 在问答界面用真实问题测试草稿，或通过 MCP 调用 `ask_question`。
- 在界面或 REST API 中完善术语、描述、SQL 属性和关系。保存时会重新生成相关嵌入向量，后续问题会使用这些修改；下次编译也会保留修改，因为它优先恢复未人工修改的占位术语，然后编译尚无术语的表。例外是：每次编译都会重新选择各连接使用的语义外键，因此关闭某个选择不会一直保留。
- 模型无法命名术语时，编译会保存一个占位术语（生成状态为 `fallback`）并记录其名称。此时该表已有术语，之后的编译会跳过它；可手动编辑占位术语，或重置语义层后重新生成。
- 对名称、描述或属性执行认证，会在界面和搜索结果中标记为已审核；这不会改变智能体的检索方式。
- 可通过**设置 → 导入/导出**、`POST /api/model/import` 或 `POST /api/model/export`，以 Ossie YAML 格式导入或导出模型定义。

## 回答问题

**ReAct：由模型选择工具。** 问答智能体以循环方式运行：`REASONING` 模型一开始没有数据模式，由它决定下一步调用哪个工具（`semanexus/retrieval/text_to_sql/react/`）。系统提示词包含**设置 → 语义输入**中的术语表定义和自定义提示词。进入循环之前，问答界面使用 `NON_REASONING` 模型把追问改写为独立问题；循环结束后，`format_and_respond` 整理答案，问答界面绘制图表。

```mermaid
flowchart TD
  q["问题：来自问答界面、REST、MCP ask_question 或评测"]
  agent{"推理模型：选择下一个工具"}
  subgraph tools["工具"]
    direction LR
    retrieve["retrieve：按语义和名称搜索语义层；展示表、列、值、定义和连接路径"]
    runsql["run_sql：根据目录及 retrieve 结果检查名称，执行查询并返回数据行"]
    grep["grep：搜索过长而无法完整展示的已保存结果"]
  end
  submit{"submit：执行相同检查并运行最终查询，或用文字回答信息类问题"}
  ans["答案 + SQL + 图表，或文字答案"]
  ref["拒答：没有通过检查的查询"]
  predict["predict：LLM 编写 PQL；KumoRFM 预测或评分"]
  q --> agent
  agent -- "调用工具" --> tools
  tools -- "返回结果" --> agent
  agent -- "最终答案" --> submit
  submit -- "通过" --> ans
  submit -- "出错，返回模型" --> agent
  agent -- "工具调用额度用完或停止调用" --> ref
  agent -. "预测类问题，且设置了 KUMO_RFM_API_URL" .-> predict
  classDef model fill:#e5eef4,stroke:#225675,color:#111
  classDef det fill:#f2f2f2,stroke:#777,color:#111
  classDef react fill:#efe6f7,stroke:#7b3fa0,color:#111
  classDef optional stroke-dasharray:5 5
  class agent react
  class retrieve,predict model
  class runsql,grep,submit det
  class grep,predict optional
```

蓝色表示调用模型；灰色表示确定性操作（SQL 或规则）；紫色表示由模型选择工具（ReAct）；虚线表示默认关闭或可选。

### 工具

| 工具 | 作用 | 类型 | 提供条件 |
| --- | --- | --- | --- |
| `retrieve` | 按语义（pgvector）和名称（子串搜索）检索语义层：术语代表表，属性代表列，此外还包括定义（SQL 属性）和分析。语义层未描述的表和列，如外键及关联表，直接在目录中搜索。每个命中结果会返回表和列及其描述、已保存的值和引用；定义及其 SQL；从新表到已展示表的连接路径（`find_join_path`）；以及每张表的近似副本。可选参数 `kinds` 可限定为术语、属性、定义或分析。`purpose=information` 时，会改为展示每个术语及其描述、同义词、属性和定义；查询为空时列出所有表，若同时指定 `kinds=["term"]` 则列出所有术语。`purpose=conversation` 默认关闭，启用时会搜索历史会话记录。 | `EMBED` + SQL，不调用 LLM | 始终提供 |
| `read_turn` | 按会话和轮次读取指定历史会话内容，长度受会话观察内容上限约束 | 数据库读取，不调用模型 | 允许从历史会话回答时提供；最后一轮不提供 |
| `run_sql` | 将查询中的表名和列名与目标数据库目录比对，对未知名称推荐最接近的实际名称，并拒绝 `retrieve` 结果中未出现的表；然后在 SQL 查询超时时间内执行，最多返回 100 行 | SQL，不调用模型 | 始终提供 |
| `submit` | 执行相同检查并运行最终查询。执行成功即作为答案；出错或发生改写时返回模型。对于信息类问题，`sql` 留空，`response` 为答案 | SQL，统计口径复核可能调用模型 | 始终提供（`TEXT_TO_SQL_REACT_SUBMIT_TOOL=false` 时改由 `run_sql(final=true)` 回答） |
| `grep` | 搜索过长而无法完整展示的 `run_sql` 结果中的所有行 | 确定性操作 | 默认关闭；设置 `TEXT_TO_SQL_REACT_GREP=true` 启用 |
| `ask_user` | 向用户提出澄清问题并返回回复；不直接回答。最后一轮或查询次数用完后不会提供 | 调用方的函数 | 默认关闭；需设置 `TEXT_TO_SQL_REACT_ASK_USER=true`、由调用方设置 `ToolContext.ask_user`，且本次处理处于 `sql` 模式（`predict` 无法看到回复） |
| `predict` | 基于 `retrieve` 展示的表构建 KumoRFM 图，使用 `NON_REASONING` 模型编写 PQL，然后进行预测；执行后结束本次处理 | `NON_REASONING` LLM + KumoRFM | 仅在设置 `KUMO_RFM_API_URL` 时提供 |

交互式问数在提交 SQL 时可复核统计口径。无分组的查询如果选择整行、使用窗口函数，或者同时输出多列且至少一列没有聚合函数，就跳过这项复核，保留明细。单列可能是已发布的统计值，多列也可能全是汇总值，两者仍可复核。分组查询沿用原有反馈流程，所有查询都保留原有的 SQL 校验。

循环本身使用推理模型，`predict` 使用非推理模型。可选的回答综合功能默认关闭；设置 `TEXT_TO_SQL_REACT_ANSWER_SYNTHESIS=true` 后，系统会在最终 SQL 执行成功后，使用非推理模型根据实际结果行和已审核的语义信息生成回答。这会增加模型调用。

回答综合会对部分数字进行一致性检查；无法生成可靠回答时，使用结果行构造简短的回退回答。结果被截断或过大时，不会让模型根据不完整的结果改写回答：通常保留已有草稿，没有草稿时使用结果行回退；数据库截断时还会附加提示。该检查不能证明回答中的每个数字都正确；没有实际查询结果的信息类回答和预测结果不会经过这个步骤。

系统没有独立的意图分类器、SQL 评判器或修复模型：推理模型读取每个工具结果并决定下一步，`run_sql` 和 `submit` 中的确定性检查会拒绝未知名称和执行失败的查询。

`submit` 还有三项检查：前两项默认开启，可设为 `false` 关闭；第三项默认关闭。空结果检查可能执行额外的数据源查询：

- `TEXT_TO_SQL_REACT_FANOUT_CHECK=true`：当连接导致聚合计算中的行重复时，将查询退回一次。它只标记性能分析能证实的情况：单列连接，且该列的采样值存在重复。
- `TEXT_TO_SQL_REACT_EMPTY_RESULT_CHECK=true`：对空结果中的最多四个过滤条件分别运行检查，并且每条查询最多一次返回那些未匹配任何数据的条件所对应的已存储值。
- `TEXT_TO_SQL_REACT_REQUIREMENTS_CHECK=true`：尝试从问题中提取明确要求，并在执行前检查 SQL 是否体现这些要求；每条未体现要求的查询最多退回一次。这会增加模型调用，不能证明 SQL 或答案正确。

这些检查都不会在最后一次尝试回答时运行；空结果检查也不会在查询需要收费的场景下探测。基于会话记忆回答时，默认记录模型提供的会话引用（`TEXT_TO_SQL_REACT_CITATIONS`）；如果引用的会话内容未读取或未展示，默认最多退回一次（`TEXT_TO_SQL_REACT_CITATIONS_READ`）。系统不强制给出引用，这项检查也不能证明回答正确。

空结果检查还会识别一种不能随数据变化重新计算的 SQL：前面的数据表查询没有找到结果，最终查询却用常量复述这一结果。系统会退回一次并要求从数据表计算。如果再次提交或已到最后一次尝试，系统会接受，并在答案中说明这是当前数据的观察结果。

关于数据本身的问题——例如有哪些表或列、某个术语是什么意思、表如何连接、某个指标如何定义——无需 SQL 即可回答：模型以 `purpose=information` 调用 `retrieve`，再提交文字答案。交互式分析会关闭这种方式并始终要求 SQL（`calculation_only`）。

### 停止条件

| 结束条件 | 结果 |
| --- | --- |
| `submit` 执行成功 | 答案、SQL、结果行（问答界面还会显示图表） |
| 信息类问题的 `submit` 未提供 SQL | 文字答案 |
| `predict` 已运行 | 预测或评分及其说明 |
| 工具调用额度用完 | 拒答；最后一轮只提供回答工具 |
| 提醒两次后仍未调用工具 | 拒答 |
| 模型端点持续失败 | 拒答 |

ReAct 智能体不会主动提出澄清问题。

### 限制

| 变量 | 默认值 | 限制范围 |
| --- | --- | --- |
| `TEXT_TO_SQL_REACT_MAX_TOOL_CALLS` | 24 | 每个问题的工具调用次数 |
| `TEXT_TO_SQL_REACT_MAX_SQL_RUNS` | 10 | 每个问题的 `run_sql` 调用次数 |
| `TEXT_TO_SQL_REACT_MAX_DESCRIPTION_CHARS` | 160 | 问数生成 SQL 时每条说明的默认显示长度。未显式设置且结果仍有空间时，同表命中列可一起显示完整说明。显式设置后按指定上限截取 |
| `TEXT_TO_SQL_REACT_MAX_INFORMATION_DESCRIPTION_CHARS` | 200 | 信息检索展示的每条目录或语义描述的字符上限 |
| `TEXT_TO_SQL_REACT_MAX_PREDICT_CALLS` | 2 | 每个问题的 `predict` 调用次数 |
| `TEXT_TO_SQL_REACT_MODEL_RETRIES` | 6 | 每次模型调用的尝试次数 |
| `TEXT_TO_SQL_REACT_MAX_OBSERVATION_CHARS` | 8000 | 单个工具结果的字符数 |
| `TEXT_TO_SQL_REACT_MAX_RESULT_ROWS` | 100 | `run_sql` 展示的结果行数 |
| `TEXT_TO_SQL_REACT_MAX_TABLES_PER_RETRIEVE` | 6 | 一次 `retrieve` 引入的表数 |
| `TEXT_TO_SQL_REACT_MAX_COLUMNS_PER_TABLE` | 25 | 对宽表展示的列数 |
| `TEXT_TO_SQL_REACT_MAX_SIBLING_COUNTS` | 4 | 一次 `retrieve` 为近似副本表执行的行数统计次数 |
| `TEXT_TO_SQL_REACT_SIBLING_COUNT_TIMEOUT_S` | 5 | 单次行数统计允许执行的秒数 |
| `TEXT_TO_SQL_REACT_SIBLINGS` | 开启 | 设为 `false` 可阻止 `retrieve` 展示近似副本表及其行数 |
| `TEXT_TO_SQL_REACT_CLIP_CATALOG` | 开启 | 控制 `retrieve` 是否截短目录描述、定义 SQL 和样本值；设为 `false` 显示完整内容 |
| `TEXT_TO_SQL_REACT_MAX_PAGE_ROWS` | 100000 | `grep` 从单个结果中保存的行数 |

完全相同的重复工具调用不会再次执行；模型会收到之前的结果，重复调用仍计入工具调用额度。

### 与 MCP 工具的关系

ReAct 工具均不是 MCP 工具。MCP 服务的工具（`check_readiness`、`search_terms`、`get_term`、`get_term_columns`、`get_term_sql_attributes`、`get_sql_attribute`、`describe_table`、`ask_question`）从外部调用公共 REST API。ReAct 工具在后端内部运行，直接读取相同的目录和本体。`retrieve` 覆盖术语和表相关工具所暴露的信息；MCP 客户端通过 `ask_question` 访问 ReAct 智能体，该工具会调用 `POST /api/chat/completions`。

## 文件处理和检索

`POST /api/documents` 每次接收一个文件。识别为对话的 JSON 内容限制为 10 MiB，返回 201，后台构建图谱。普通文档上限为 50 MiB，新文件排队后返回 202。轮询 `GET /api/documents/{file_id}`，就绪后用 `GET /api/documents/{file_id}/chunks` 回查分段。用 `GET /api/documents/search` 查询普通文档时不会返回个人会话。替换文件需显式指定 `replace=true`，新版就绪前仍可检索原版本。

`PARSE` 是单独配置的可选页面解析角色，不继承聊天端点和密钥。未启用时仍可解析 DOCX 和 PPTX 中的文字。启用前核实图片和页面是否允许发送到指定服务。详见[文件类型与权限](#uploaded-files)和[页面解析服务](#page-reader)。

若通过兼容 Chat Completions 的端点使用 `qwen-vl-ocr` 或 `qwen3-vl-plus`，请将相应名称填入 `PARSE_MODEL`。这两个模型使用纯文字转录指令，单次输出上限为 8192 个令牌。PDF 分段保留页码，不提供版面坐标或可靠的表格结构。请对照原件核实关键数字和条款。

## 设置

| 位置 | 设置项 | 影响范围 |
| --- | --- | --- |
| **设置 → 连接**或 `CONNECTION_STRINGS` | 源数据库和连接测试 | 摄取、问答 |
| **设置 → 语义编译** | 启用编译、不同值扫描、重置语义层 | 生成本体 |
| **设置 → PII 设置** | PII 检测 | 目录摄取 |
| **设置 → 标签**、**规则** | 每个处理阶段结束后重新应用的标签规则 | 目录和本体标签 |
| **设置 → 语义输入** | 补充词汇和自定义提示词 | 两者均用于问答。启用编译补充资料后，补充词汇也用于语义编译 |
| **设置 → 智能体设置** | SQL 查询超时、SQL 结果可视化 | 问答 |
| **设置 → 导入/导出** | Ossie YAML 导入和导出、重新生成嵌入向量 | 本体 |
| **设置 → 单点登录** | SSO | 访问 |
| 环境变量（`.env`、Helm values） | `REASONING_*`、`NON_REASONING_*`、`EMBED_*`、`RERANK_*`、`DEFAULT_MODELS_*` | 所有模型调用 |
| 环境变量 | `KUMO_RFM_API_URL`、`KUMO_RFM_API_KEY`、`KUMO_MAX_*` | 预测 |
| 环境变量 | `TEXT_TO_SQL_REACT_*` | ReAct 限制（见[限制](#限制)）和可选的 `submit` 检查 |
| 环境变量 | `SEMANTIC_LLM_MAX_INFLIGHT`、`PREVENT_SEMANTIC_FK_DB_QUERIES`、`ENABLE_TABLE_SQL_ATTRIBUTES` | 编译并发数、外键推断是否查询源数据库，以及术语是否获得基于表派生的 SQL 属性 |

[`.env.example`](../.env.example) 记录了所有环境变量。

<a id="english"></a>

# SemaNexus architecture

This page lists every step SemaNexus runs to generate an ontology and to
answer a question: what each step does, whether it calls a model, whether it
runs by default, and the setting that controls it. The
[README](../README.md#how-it-works) has the short version.

The four general model roles are listed in [Models](../README.md#models): `REASONING`,
`NON_REASONING`, `EMBED`, and `RERANK`. "LLM" below names which of the first
two a step uses.

- [Services](#services)
- [Generate an ontology](#generate-an-ontology)
- [Answer a question](#answer-a-question)
- [Settings](#settings)

## Services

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

| From | To | Why |
| --- | --- | --- |
| Browser, REST scripts | Web app (3000) | All client traffic, authenticated by Better Auth sessions or API tokens |
| MCP server (3003) | Web app (3000) | Calls the public API as the signed-in user (`SEMANEXUS_API_URL`) |
| Web app | Backend (3001) | Proxies `/api/...` and forwards the user identity (`PYTHON_API_URL`) |
| Web app | Postgres | Users, sessions, settings (Prisma, `frontend` schema) |
| Backend | Ingestion service (3002) | Triggers ingest, delete, reset, and compile; takes uploaded documents (`INGESTION_SERVICE_URL`) |
| Backend, ingestion service | Postgres + pgvector | Catalog, ontology, embeddings (`public` schema) |
| Backend, ingestion service | Source databases | Answer queries; extract schemas and sample values |
| Backend, ingestion service | Model endpoints | Every model call below |
| Backend, ingestion service | Vault (optional) | Connection credentials, when Vault is configured (`VAULT_ADDR` and related variables) |
| Backend | KumoRFM (optional) | Predictions, when `KUMO_RFM_API_URL` is set |

The MCP server isn't part of Docker Compose or the Helm chart; run it next to
your deployment as described in [docs/mcp.md](./mcp.md). Keep ports 3001 and
3002 on a private network. Both Python services verify a gateway credential derived from AUTH_SECRET.

## Generate an ontology

```mermaid
flowchart TD
  subgraph inputs["Inputs"]
    direction LR
    i1[("Schema, keys, declared foreign keys")]
    i2[("Query history")]
  end
  subgraph ingest["Catalog ingest"]
    direction LR
    c1["SQL: extract tables, columns, keys, views, queries"] --> c2["Rules + LLM: detect PII"] --> c3["EMBED: index tables and columns"]
  end
  subgraph pertable["Semantic compilation: per-table pass"]
    direction LR
    p1["SQL: sample values, distinct values, date formats"] --> p2["LLM: foreign key candidates, junction tables"] --> p3["LLM: column descriptions, terms, synonyms"]
  end
  subgraph cross["Semantic compilation: cross-table pass"]
    direction LR
    x0["Rules: group copies of a schema into term families"] --> x1["EMBED + LLM: semantic foreign keys, confirmed against the data"] --> x2["LLM: attach foreign key columns left unlinked"] --> x3["LLM: SQL attributes from query history"] --> x4["LLM + RERANK: SQL attributes for bridge tables"] --> x5["LLM: describe column attributes"]
  end
  subgraph output["Output"]
    direction LR
    o1[("Ontology and embeddings: Postgres + pgvector")] --> o2["Certify: test with questions, refine, mark certified (UI or REST)"]
    o1 <--> o3["Import or export: Ossie YAML"]
  end
  inputs --> ingest --> pertable --> cross --> output
  output -. "preserve edits, retry eligible placeholders and compile new tables" .-> pertable
  classDef model fill:#e5eef4,stroke:#225675,color:#111
  classDef det fill:#f2f2f2,stroke:#777,color:#111
  classDef optional stroke-dasharray:5 5
  class c2,c3,p2,p3,x1,x2,x3,x4,x5 model
  class c1,p1,x0 det
  class c2 optional
```

Green: model call. Gray: deterministic (SQL or rules). Dashed: off by default or optional.

Catalog ingest runs in the ingestion service at startup, every 24 hours, and
whenever a connection is added. Semantic compilation is off until an admin
turns it on in **Settings → Semantic Compilation**; then it runs at startup,
every 24 hours, and on demand. Each pass retries eligible placeholders before processing tables without terms. It preserves human edits and reports any remaining placeholders in Settings.

### Inputs

| Input | Source | Required |
| --- | --- | --- |
| Tables, columns, views, primary keys, declared foreign keys | Each connection | Yes |
| Table and column descriptions | The first catalog import reads comments from PostgreSQL, DuckDB, MySQL, Snowflake and ClickHouse, and table descriptions from BigQuery, where available. Later imports preserve edits. A type or nullability change can fill a blank column description from the source. | No |
| Query history | The connector, where the engine exposes it (for example Snowflake's `QUERY_HISTORY`) | No |
| Custom analyses (saved SQL) | Created in the UI or API, or imported | No |
| Prior ontologies and semantic models | **Settings → Import / Export** (Ossie YAML) | No |

### Catalog ingest

`semanexus/ingestion_service/ingest.py` (`run_ingest`)

| Step | Kind | Default | Controlled by |
| --- | --- | --- | --- |
| Extract tables, columns, keys, views, and query history | SQL | On | Connections (**Settings → Connections** or `CONNECTION_STRINGS`) |
| Detect PII and tag columns | Rules first, then `REASONING` LLM for columns the rules can't decide | Off | **Settings → PII Settings** |
| Embed tables and columns into pgvector | `EMBED` | On | `EMBED_*` |
| Replay tagging rules (only when compilation is off) | Rules | On when rules exist | **Settings → Rules** |

### Per-table pass

`semanexus/semantic/visit_enter.py` (`process_table`), three tables at a
time. All LLM calls in compilation use the `REASONING` model, capped at
`SEMANTIC_LLM_MAX_INFLIGHT` (6) concurrent requests, or at `LLM_MAX_INFLIGHT`
when that is set lower.

| Step | Kind | Default | Controlled by |
| --- | --- | --- | --- |
| Sample up to 1,000 rows; mark a column unique when at least 95% of its sampled values are distinct (`distinct_ratio`); keep the lowest distinct values of suspected key columns | SQL | On | Needs a live connection. The sample runs when any of `data_profiling_enabled` (uniqueness and `distinct_ratio`), `columns_sample_values_enabled` (sample values) or `date_time_format_detection_enabled` is on; each saves only its own part |
| Distinct values of low-cardinality columns | SQL | On | `distinct_value_probing_enabled` flag (**Settings → Management**); also needs `columns_sample_values_enabled` |
| Find columns that hold no value: a column that is NULL in every sampled row is counted over the whole table, one `COUNT` statement per 500 columns. A column with no value is stored with an empty `sample_values` list, and text-to-SQL says so when it shows the column | SQL | On | Same flags as the distinct values step: `distinct_value_probing_enabled` and `columns_sample_values_enabled` |
| Record code mappings and possible missing-value markers from sample rows, and units explicitly indicated by column names. Descriptions and SQL generation use this evidence | Rules (`semantic/value_notes.py`) | On | Runs when column samples are collected, without additional queries |
| Extract example values from column descriptions. Keep the original descriptions and treat these examples as incomplete | LLM, in the foreign key detection call (`semantic/description_values.py`) | Off | `description_sample_values_enabled` flag (env `DESCRIPTION_SAMPLE_VALUES_ENABLED`); overrides `columns_sample_values_enabled`, `distinct_value_probing_enabled` and the key-value probes of `semantic_fk_validation_enabled` |
| Infer date formats from samples | Rules (`semantic/date_format.py`) | On | `date_time_format_detection_enabled` flag |
| Find foreign key candidates; mark junction tables | LLM, merged with declared keys (`semantic/fk_suggester.py`) | On; a table is marked as a junction only when the `junction_tables_enabled` flag is on (on by default; env `JUNCTION_TABLES_ENABLED`) | — |
| Write column descriptions | LLM (`semantic/deterministic.py`) | When the `description_generation_enabled` flag is on (on by default; env `DESCRIPTION_GENERATION_ENABLED`). Also gates the descriptions written for unmatched foreign key columns | — |
| Name terms, with descriptions, synonyms, and display names. The first call labels the first `TERM_COLUMN_BATCH_SIZE` (40) columns and sees the rest by name, type and a short description, so its terms cover the whole table; each further batch gets a follow-up call that assigns its columns to those terms, asking once more for any it leaves out. Columns whose follow-up fails, or that are still left out or given no usable label, keep their column names and are named in the compile log | LLM (`semantic/term_extractor.py`) | On | `TERM_COLUMN_BATCH_SIZE`, `TERM_MAX_TOKENS` (4,096) |
| Embed terms | `EMBED` (`semantic/embed.py`) | On | — |
| Propose derived-metric SQL attributes from each term's columns | LLM + rules (`semantic/sql_attribute_extractor.py`) | Off | `ENABLE_TABLE_SQL_ATTRIBUTES` |

### Cross-table pass

`semanexus/semantic/compile.py` (`run_semantic_compilation`)

| Step | Kind | Default | Code |
| --- | --- | --- | --- |
| Group tables that are copies of one schema told apart by a name prefix (`OLD_ROOMS`, `NEW_ROOMS`) into term families, so later stages can tell the copies apart | Rules (+ `EMBED` to re-index changed attributes) | On | `semantic/term_families.py` (`resolve_term_families`) |
| Link each foreign key column to the term attribute it references: declared key first; otherwise embedding search and an LLM pick, confirmed by comparing the two columns' distinct values, then a shortlist of keys whose values hold the column's. With validation on, an inferred link requires a matching row (retried with both sides cast to text) and a duplicate-free non-null target key after any explicit cast or trim. Sampled uniqueness nominates candidates; it does not verify the key. Concurrent checks share one duplicate scan per target and comparison mode. A timeout leaves the source eligible for a later compile rather than attaching it as an unmatched attribute. An inferred link never points into another family's copy of a table | `EMBED` + LLM + SQL | On; the value and join checks run only when the `semantic_fk_validation_enabled` flag is on (on by default; env `SEMANTIC_FK_VALIDATION_ENABLED`) | `semantic/semantic_fk.py` (`resolve_semantic_fks`) |
| Choose one default join per group of alternative links | LLM, deterministic fallback | On | `select_semantic_fk_join_defaults` |
| Attach foreign key columns no link was found for to their table's term, or to a new term for a junction table | LLM + `EMBED` | On | `semantic/unmatched_fks.py` (`attach_unmatched_fk_columns`) |
| Suggest SQL attributes from up to 10 expressions per term in query history. Usage ranking isn't active yet, so these are the first 10 found, not the most used | Parse (rules) + LLM | On | `semantic/sql_attribute_suggester.py` |
| Write SQL attributes for bridge tables; the reranker picks the term that owns each | LLM + `RERANK` | On | `semantic/bridge_tables.py` |
| Describe each column attribute in one sentence from its term, column, samples, format, the foreign keys at either end, and its family | LLM | When the `description_generation_enabled` flag is on | `semantic/attribute_descriptions.py` (`describe_column_attributes`) |
| Digest the Supplements (`frontend.acronyms`, read as `name: description`) this database hasn't digested: notes on tables and columns, and SQL attributes. Notes never rewrite a description: they are shown after it wherever it is embedded or shown to the SQL agent, and the Terms of noted tables are re-embedded. The Term, Column Attribute and catalog table and column pages show them under "Notes from Supplements" (a table's page also its columns'), where a person may remove one from that page, leaving it on the others, until the Supplement's text changes; removed from a Term's page, it also leaves that Term's embedded text, and removed from all its pages, it is deleted; a SQL attribute's page names the Supplement that drafted it until it is curated; and each Supplement on **Settings → Semantic Input** links to the pages it enriched. A note that contradicts a certified or person-edited Term or attribute description is not stored. A failure is logged and doesn't fail the compile | `EMBED` + LLM | Off; `supplement_digest_enabled` flag (env `SUPPLEMENT_DIGEST_ENABLED`). Flag or not, the compile starts by removing the notes and SQL attributes of deleted Supplements and the notes of edited ones (`remove_stale_supplements`) | `semantic/supplements.py` (`digest_supplements`) |
| Replay tagging rules over the catalog and ontology | Rules | On when rules exist | `ingestion_service/semantic_scheduler.py` |

`RERANK` is used only in the bridge-table step. Answering doesn't call it.

### Output and certification

- The ontology lives in Postgres (terms, column attributes, SQL attributes,
  semantic foreign keys) with embeddings in pgvector.
- Test the draft with real questions in Chat, or with `ask_question` over MCP.
- Refine terms, descriptions, SQL attributes, and relationships in the UI or
  through the REST API. Edits are re-embedded when saved, so the next question
  uses them, and the next compilation keeps them: it compiles only tables that
  don't have a term yet. One exception: every compilation re-selects which
  semantic foreign key each join uses, so turning one off doesn't stick.
- When the model fails to name a term, compilation stores a placeholder term
  (generation status `fallback`) instead and logs its name. The table then has a term,
  so later compilations skip it; edit the placeholder by hand, or reset the
  semantic layer to regenerate it.
- Certifying a name, description, or attribute marks it as reviewed in the UI
  and in search results. It doesn't change how the agent retrieves.
- Import and export model definitions as Ossie YAML with **Settings → Import /
  Export**, `POST /api/model/import`, or `POST /api/model/export`.

## Answer a question

**ReAct, model-chosen tools.** The answering agent is a loop: the
`REASONING` model starts with no schema and decides which tool to call next
(`semanexus/retrieval/text_to_sql/react/`). Its system prompt carries the
glossary definitions and custom prompts from **Settings → Semantic Input**.
Before the loop, Chat rewrites a follow-up as a standalone question with the
`NON_REASONING` model; after it, `format_and_respond` assembles the answer and
Chat draws a chart.

```mermaid
flowchart TD
  q["Question: chat, REST, MCP ask_question, or eval"]
  agent{"Reasoning model: choose the next tool"}
  subgraph tools["Tools"]
    direction LR
    retrieve["retrieve: search the semantic layer by meaning and name; show tables, columns, values, definitions, join paths"]
    runsql["run_sql: check names against the catalog and what retrieve showed, run the query, return rows"]
    grep["grep: search a saved result too long to show"]
  end
  submit{"submit: same checks, run the final query, or answer an information question in words"}
  ans["Answer + SQL + chart, or a worded answer"]
  ref["Refusal: no accepted query"]
  predict["predict: LLM writes PQL; KumoRFM forecast or score"]
  q --> agent
  agent -- "tool call" --> tools
  tools -- "result" --> agent
  agent -- "final answer" --> submit
  submit -- "accepted" --> ans
  submit -- "error, back to the model" --> agent
  agent -- "out of tool calls, or stops calling tools" --> ref
  agent -. "predictive question, KUMO_RFM_API_URL set" .-> predict
  classDef model fill:#e5eef4,stroke:#225675,color:#111
  classDef det fill:#f2f2f2,stroke:#777,color:#111
  classDef react fill:#efe6f7,stroke:#7b3fa0,color:#111
  classDef optional stroke-dasharray:5 5
  class agent react
  class retrieve,predict model
  class runsql,grep,submit det
  class grep,predict optional
```

Green: model call. Gray: deterministic (SQL or rules). Purple: model-chosen tool (ReAct). Dashed: off by default or optional.

### Tools

| Tool | What it does | Kind | Offered |
| --- | --- | --- | --- |
| `retrieve` | Searches the semantic layer by meaning (pgvector) and by name (substring search): terms stand for tables, attributes for columns, plus definitions (SQL attributes) and analyses. Tables and columns the semantic layer doesn't describe, such as foreign keys and link tables, are searched in the catalog directly. Every hit comes back as tables and columns with their descriptions, stored values, and references; definitions with their SQL; join paths from new tables to tables already shown (`find_join_path`); and near-copies of each table. Optional `kinds` narrows to terms, attributes, definitions, or analyses. With `purpose=information`, it shows each term with its description, synonyms, attributes, and definitions instead, and an empty query lists every table, or every term with `kinds=["term"]`. With `purpose=conversation`, off by default, it searches past conversation transcripts. | `EMBED` + SQL, no LLM | Always |
| `read_turn` | Reads a named turn from a conversation, subject to the conversation observation size limit | Database read, no model | When conversation answers are offered, except on the last turn |
| `run_sql` | Checks the query's table and column names against the catalog of the database it runs on, suggesting the closest real names for unknown ones, and rejects tables no `retrieve` result named. Then runs it under the SQL query timeout and returns up to 100 rows | SQL, no model | Always |
| `submit` | Applies the same checks and runs the final query. A clean run is the answer; an error or a rewrite goes back to the model. For an information question, `sql` is left empty and `response` is the answer | SQL, optional model review of counting scopes | Always (with `TEXT_TO_SQL_REACT_SUBMIT_TOOL=false`, `run_sql(final=true)` answers instead) |
| `grep` | Searches all rows of a `run_sql` result too long to show | Deterministic | Off; `TEXT_TO_SQL_REACT_GREP=true` |
| `ask_user` | Asks the user a clarification question and returns the reply. Never answers; not offered on the last turn or after the queries run out | Caller's function | Off; `TEXT_TO_SQL_REACT_ASK_USER=true`, the caller sets `ToolContext.ask_user`, and the episode is in `sql` mode (`predict` would not see the reply) |
| `predict` | Builds a KumoRFM graph over the tables `retrieve` showed, writes PQL with the `NON_REASONING` model, and predicts. Ends the episode | `NON_REASONING` LLM + KumoRFM | Only when `KUMO_RFM_API_URL` is set |

Interactive SQL submissions can trigger a review of counting scopes. Ungrouped queries skip that review when they select a wildcard, use a window in the output, or return several columns with at least one non-aggregate expression. A single published metric or several aggregate measures can still be reviewed. Grouped queries retain feedback-only review. SQL validation applies in all cases.

The loop uses the reasoning model, and `predict` uses the non-reasoning model.
Answer synthesis is off by default. With `TEXT_TO_SQL_REACT_ANSWER_SYNTHESIS=true`,
the non-reasoning model makes an additional call after the final SQL executes to
write an answer from the returned rows and reviewed semantic information.
The limited number check can trigger a retry; if synthesis fails, the system
falls back to an answer built from the rows. Truncated or oversized results are
not rewritten from a partial preview: the draft is normally retained, with a
rows-only fallback when no draft is available. Database truncation also adds a
notice. This check is not proof that
every number is correct; information answers and predictions without executed
rows skip synthesis.

There's no separate intent classifier, SQL judge, or repair model: the reasoning
model reads each tool result and decides what to do next, and deterministic
checks in `run_sql` and `submit` reject unknown names and failing queries.

`submit` applies three more checks. The first two are on by default and can be disabled with `false`; the requirements check is off by default. Empty-result checks may execute additional queries against the data source.
`TEXT_TO_SQL_REACT_FANOUT_CHECK=true` sends a query back once when a join
repeats the rows an aggregate adds up. It flags only what profiling proves: a
single-column join on a column whose sampled values repeat.
`TEXT_TO_SQL_REACT_EMPTY_RESULT_CHECK=true` runs up to four filters of an empty
result on their own and, once per query, sends back the stored values for
those that match nothing.
`TEXT_TO_SQL_REACT_REQUIREMENTS_CHECK=true` extracts explicit requirements from
the question and checks whether the SQL shows them before it runs. A query
missing one is sent back at most once. This adds a model call and cannot prove
the SQL or answer correct. None runs on the last answer attempt, and the
empty-result check doesn't probe where queries are charged. For answers using conversation memory, model-provided conversation citations are recorded by default (`TEXT_TO_SQL_REACT_CITATIONS`); a citation to an unread or unseen turn may be rejected once (`TEXT_TO_SQL_REACT_CITATIONS_READ`). Citations are not mandatory, and the check does not prove the answer correct.

The empty-result check also detects a constant query that repeats an earlier
empty table read. It asks for a query that recomputes the result from the data.
If submitted again or on the last attempt, the answer identifies it as an
observation of the current data.

Questions about the data itself (which tables or columns exist, what a term
means, how tables connect, how a measure is defined) are answered without SQL:
the model calls `retrieve` with `purpose=information` and submits the answer in
words. Interactive analysis turns this off and always asks for SQL
(`calculation_only`).

### Stop conditions

| End | Result |
| --- | --- |
| `submit` runs cleanly | Answer, SQL, rows (and a chart in Chat) |
| `submit` with no SQL, for an information question | Answer in words |
| `predict` runs | Forecast or score with an explanation |
| Tool budget used up | Refusal. On the last turn only the answering tool is offered |
| No tool call after two nudges | Refusal |
| The model endpoint keeps failing | Refusal |

The ReAct agent doesn't ask clarifying questions.

### Limits

| Variable | Default | Bounds |
| --- | --- | --- |
| `TEXT_TO_SQL_REACT_MAX_TOOL_CALLS` | 24 | Tool calls per question |
| `TEXT_TO_SQL_REACT_MAX_SQL_RUNS` | 10 | `run_sql` calls per question |
| `TEXT_TO_SQL_REACT_MAX_PREDICT_CALLS` | 2 | `predict` calls per question |
| `TEXT_TO_SQL_REACT_MODEL_RETRIES` | 6 | Attempts per model call |
| `TEXT_TO_SQL_REACT_MAX_OBSERVATION_CHARS` | 8000 | Characters of one tool result |
| `TEXT_TO_SQL_REACT_MAX_RESULT_ROWS` | 100 | Rows `run_sql` shows |
| `TEXT_TO_SQL_REACT_MAX_TABLES_PER_RETRIEVE` | 6 | Tables one `retrieve` introduces |
| `TEXT_TO_SQL_REACT_MAX_COLUMNS_PER_TABLE` | 25 | Columns shown for a wide table |
| `TEXT_TO_SQL_REACT_MAX_SIBLING_COUNTS` | 4 | Row counts one `retrieve` runs for near-copy tables |
| `TEXT_TO_SQL_REACT_SIBLING_COUNT_TIMEOUT_S` | 5 | Seconds one of those row counts may run |
| `TEXT_TO_SQL_REACT_SIBLINGS` | on | `false` stops `retrieve` from showing near-copy tables and their row counts |
| `TEXT_TO_SQL_REACT_CLIP_CATALOG` | on | `false` shows catalog descriptions, SQL definitions and samples without clipping |
| `TEXT_TO_SQL_REACT_MAX_PAGE_ROWS` | 100000 | Rows `grep` saves from one result |

A repeated identical tool call isn't run again; the model is pointed to the
earlier result, and the repeat still counts against the tool budget.

### Relation to the MCP tools

None of the ReAct tools are MCP tools. The MCP server's tools
(`check_readiness`, `search_terms`, `get_term`, `get_term_columns`,
`get_term_sql_attributes`, `get_sql_attribute`, `describe_table`,
`ask_question`) call the public REST API from outside.
The ReAct tools run inside the backend and read the same catalog and ontology
directly. `retrieve` covers what the term and table tools expose, and an MCP
client reaches the ReAct agent through `ask_question`, which calls
`POST /api/chat/completions`.

## Uploaded files

**Settings → File Management** and `POST /api/documents` take one kind of
request for every file. The server applies the same checks to both.

| File | Becomes | Who can find it |
| --- | --- | --- |
| json, txt or md holding a chat transcript as JSON | A conversation, stored before the request returns (`201`) | Its uploader |
| json, txt or md holding a transcript with a broken message, or a ChatGPT, Claude, Gemini API or ShareGPT chat | Nothing; refused with `422` | No one |
| docx, pptx, html, pdf, any other txt, md or json | A document, queued for the ingestion service (`202`) | Upload managers. It is shared, not private to its uploader |

A file counts as a chat only if a speaker in it has a known role name: user,
human, customer, assistant, ai, bot, model or agent. A chat with only other role
names, in a format not listed above, or saved as plain text, is not recognised
and becomes a shared document.

A document moves through `queued`, `parsing` and `embedding` to `ready`, or to
`failed` with the reason. An API caller polls `GET /api/documents/{file_id}`
until it is one of the last two. The file itself is deleted at that point: only
its text, split into chunks, and their embeddings are kept.

- **Reading:** docx, pptx and html are read locally with Docling, and txt, md and
  json by built-in readers. Pdf pages, and the pictures inside docx and pptx
  files, are sent as images to the `PARSE` model, the page reader. No link in a
  file is followed.
  When that model does not answer, a pdf's own stored text is used: table layout,
  headings and text inside pictures are lost, and a scanned page fails the
  document. Upload the file again with `replace=true` to read it in full later.
  A single page on which the model finds nothing also gets its stored text, if it
  has any.
  The document's `parser` says how it was read: `docling` (docx, pptx, html),
  `text` (txt, md), `json`, and for a pdf `page-reader` or
  `pdf-stored-text` when any page came from the stored text.
- **Replacing:** `replace=true` uploads a new version. The current one stays
  searchable until the new one is ready, and text that did not change keeps its
  embedding.
- **Finding:** `GET /api/documents/search` returns the closest chunks. Each has
  its page, slide, section or JSON path. The answering agent does not search
  documents yet.
- **Not read:** hidden slides, reviewer comments, files with macros, and files
  that need a password.
- **Personal data:** PII detection covers table columns only. Text in uploaded
  documents is indexed without being checked.

The ingestion service keeps waiting files on its own disk, so it runs as a
single replica.

### Page reader

The `PARSE` model reads pdf pages and the pictures inside docx and pptx files.

Configure `PARSE_ENDPOINT`, `PARSE_MODEL` and, when required, `PARSE_API_KEY`
separately. These settings never inherit a chat key, endpoint or model.
A URL ending in `/parse` uses multipart uploads and requires a key. For chat
completions, `qwen-vl-ocr` and `qwen3-vl-plus` use plain transcription with an
8192-token output limit. PDF chunks retain page numbers. Check critical figures
and terms against the original. Plain text lacks layout coordinates and may
lose table structure. Other chat models receive the layout prompt and should
return regions with normalized bounding boxes, text and class labels.
Without a configured page reader, PDF uploads are unavailable and pictures
inside Office files are skipped.

Restart the backend and the ingestion service after a change. Files that were
already read stay as they are until you upload them again with `replace=true`.

## Settings

| Where | Setting | Affects |
| --- | --- | --- |
| **Settings → Connections** or `CONNECTION_STRINGS` | Source databases and connection tests | Ingest, answering |
| **Settings → Semantic Compilation** | Enable compilation, Distinct Value Scanning, Reset Semantic Layer | Generate |
| **Settings → PII Settings** | PII detection | Catalog ingest |
| **Settings → Tags**, **Rules** | Tagging rules replayed after each pass | Catalog and ontology labels |
| **Settings → Semantic Input** | Supplements (glossary definitions) and custom prompts | Answering; Supplements also the semantic layer, when their digest is on |
| **Settings → Agent Settings** | SQL query timeout, Visualize SQL Results | Answering |
| **Settings → Import / Export** | Ossie YAML import and export, Regenerate Embeddings | Ontology |
| **Settings → Single Sign-On** | SSO | Access |
| Environment (`.env`, Helm values) | `REASONING_*`, `NON_REASONING_*`, `EMBED_*`, `RERANK_*`, `DEFAULT_MODELS_*` | Every model call |
| Environment | `KUMO_RFM_API_URL`, `KUMO_RFM_API_KEY`, `KUMO_MAX_*` | Predictions |
| Environment | `TEXT_TO_SQL_REACT_*` | ReAct limits (see [Limits](#limits)) and the optional `submit` checks |
| Environment | `SEMANTIC_PROBE_BUDGET_SECONDS`, `SEMANTIC_PROBE_MAX_TIMEOUTS`, `SEMANTIC_FK_CHECK_BUDGET_SECONDS` | How long one compile may spend on value probes and on foreign key checks per source |
| Environment | `SEMANTIC_LLM_MAX_INFLIGHT`, `PREVENT_SEMANTIC_FK_DB_QUERIES`, `ENABLE_TABLE_SQL_ATTRIBUTES` | Compilation concurrency, whether foreign key inference queries the source, and whether terms get table-derived SQL attributes |
| Environment | `TERM_COLUMN_BATCH_SIZE`, `TERM_MAX_TOKENS` | Term extraction: columns per call, and the output token cap of the Term calls |

[`.env.example`](../.env.example) documents every environment variable.

## 从列描述提取样例值

启用 `description_sample_values_enabled`（环境变量 `DESCRIPTION_SAMPLE_VALUES_ENABLED`）后，外键分析同时提取列描述中列举的值。跳过敏感列和 JSON 列，不修改已保存的列描述。此开关默认关闭。开启后跳过常规样例、去重和键值探测，数据分析和日期格式识别仍可能读取有限行数。
