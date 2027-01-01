"""
 @Time    : 2026/12/02 11:44
 @Author  : zhanglp8181
 @File    : i18n.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

MCP presentation text. Tool identifiers and returned business data stay unchanged."""

from __future__ import annotations

from typing import Literal

Locale = Literal["zh-CN", "en"]
DEFAULT_LOCALE: Locale = "zh-CN"


def message(locale: Locale, english: str, chinese: str, **values: object) -> str:
    return (chinese if locale == "zh-CN" else english).format(**values)


TOOL_DESCRIPTIONS_ZH = {
    "search_terms": "搜索业务术语表。术语是 SemaNexus 从已连接数据库中编译出、能让人理解的业务概念，例如“客户”“未结订单”“净收入”，每个术语都映射到实际字段和 SQL 表达式。在提问之前，先用此工具了解业务词语在当前部署中的真实含义。",
    "get_term": "获取一个业务术语的描述、同义词及相关术语。在使用 search_terms 后调用，以确认该术语的含义符合预期。",
    "get_term_columns": "列出业务术语映射到的物理表字段，以便从业务概念找到背后的数据。",
    "get_term_sql_attributes": "列出业务术语下定义的 SQL 属性，例如利润率、比率或滚动合计。复用前检查认证和复核状态；review_status 为 incompatible 表示数据源结构已变化，需要重新审核，不能当作有效认证定义。",
    "get_sql_attribute": "获取一个 SQL 属性的表达式、所属术语、用途及复核状态。review_status 为 incompatible 时，先按当前数据源结构复核，不要直接复用。",
    "describe_table": "描述一张表的业务含义，包括业务术语、已保存查询及与其他表的语义外键。关系证据说明该连接来自数据库约束还是模型推断，以及是否经过字段值或实际关联验证；优先采用证据充分的关系，对未验证的模型推断谨慎使用。",
    "ask_question": "使用自然语言询问此 SemaNexus 实例所连接的数据。系统根据语义层理解问题，编写并运行 SQL，返回答案及所用 SQL。\n\n这是主要问答工具。完整运行包含多次串行模型调用，通常需要数十秒。请优先提出一个完整问题。",
    "check_readiness": "检查此 SemaNexus 实例能否回答问题，分别检查数据目录是否已采集、是否存在可执行 SQL 的数据库连接，以及语义层是否已编译。三者均需要就绪。\n\n第一次使用陌生实例时，或 ask_question 返回空答案时，先执行此检查。四个读取成本较低，可以区分部署未就绪和问题未被理解。\n\n当前账户无权检查的事实放在 unverified 中，不作为阻断项。即使 unverified 非空，只要结果为 ready，仍可提问。",
}

INSTRUCTIONS_ZH = """\
SemaNexus 回答有关组织结构化数据的问题。它在已连接数据库上维护编译好的语义层，将业务术语映射到真实数据库字段和经过审核的 SQL 表达式。

需要从数据取得实际答案时，使用 `ask_question`。该工具运行完整的自然语言转 SQL 智能体，返回答案、执行的 SQL 和结果行。

其他工具用于在提问前理解词汇、在提问后检查假设。通常可以按以下顺序操作：

1. 使用 `search_terms` 查询业务词语在当前部署中的定义。不同部署的定义可能不同，例如“活跃客户”对应特定 SQL，不能自行猜测。
2. 使用 `ask_question` 获取答案。

`check_readiness` 检查的是实例能否回答任何问题。没有数据库连接的实例仍能正常读取，但所有问题都会失败。首次提问或 `ask_question` 返回空答案时应检查就绪状态；空答案更常见于部署尚未配置，而不是问题被误解。

通过语义层工作。`get_term_columns` 给出术语对应的物理字段，`get_term_sql_attributes` 和 `get_sql_attribute` 给出已审核的表达式，`describe_table` 描述表的含义。这里不提供浏览数据库、模式或原始字段的工具；问题通过业务术语表回答。

所有工具均为读取操作，不会修改目录、术语表或底层数据库。
"""

PARAMETER_LABELS_ZH = {
    "question": ("问题", "使用自然语言提出的问题。"),
    "conversation_id": (
        "会话 ID",
        "继续已有会话，使追问能够参考前面的轮次。调用者需要会话写入权限，上一问题运行期间不能再提交问题。",
    ),
    "evidence": ("权威证据", "与问题分开提供的可选权威证据。"),
    "query": ("搜索词", "按术语名称进行不区分大小写的子串筛选。"),
    "skip": ("跳过行数", "在当前页开始前跳过的行数。"),
    "limit": ("每页数量", "每页最多 100 行。省略时在单次响应中返回全部匹配行。"),
    "term_id": ("术语 ID", None),
    "attr_id": ("SQL 属性 ID", None),
    "table_id": ("表 ID", None),
    "max_distance": (
        "最大距离",
        "候选项可计入的最大 L2 向量距离，数值越低表示匹配越接近。",
    ),
}

OUTPUT_LABELS_ZH = {
    "answer": "问题的自然语言答案。",
    "sql": "产生结果行的 SQL。",
    "rows": "结果行，最多返回 100 行。",
    "row_count": "截断前查询返回的行数。",
    "truncated": "匹配行数超过 100 时为 true。",
    "reasoning": "智能体的操作过程，每个步骤占一行。",
    "ready": "当问题可以被理解和执行且有数据可查询时为 true。",
    "semantic_layer_built": "业务术语表是否已编译。调用者无权查看时为 null。",
    "can_execute_sql": "是否存在可执行 SQL 的数据库连接。调用者无权查看时为 null，对非管理员而言这很常见。",
    "catalog_present": "是否有数据库已采集供问题查询。调用者无权查看时为 null。",
    "databases": "目录中的数据库。目录可在连接删除后继续存在，因此该列表非空时 can_execute_sql 仍可能为 false。",
    "blockers": "阻碍就绪的原因及处理方式。就绪时为空。",
    "unverified": "调用者无权检查的事实。这些项目不表示部署未就绪，ready 为 true 时仍可提问。",
}


# Titles and descriptions come from the checked-in OpenAPI schema. These map
# metadata only; field names, constraints, examples, and returned values stay intact.
OUTPUT_SCHEMA_TITLES_ZH = {
    "Attribute": "属性",
    "Certification": "认证状态",
    "Certified": "是否已认证",
    "Color": "颜色",
    "Column Attribute Counts": "列属性数量",
    "Column Name": "字段名称",
    "Column Attribute Id": "列属性 ID",
    "ColumnAttribute": "列属性",
    "ColumnRef": "字段引用",
    "Count": "数量",
    "Containment": "值包含比例",
    "Created": "创建时间",
    "Created By": "创建人",
    "Data": "数据",
    "Data Backed": "是否有数据支持",
    "DataResponse[SqlAttribute]": "SQL 属性响应",
    "DataResponse[TableExplorationDetails]": "表探索详情响应",
    "DataResponse[TermDetail]": "术语详情响应",
    "Database Name": "数据库名称",
    "Datatype": "数据类型",
    "Db Id": "数据库 ID",
    "Description": "描述",
    "Description Certified": "描述是否已认证",
    "Description Suggestion": "建议描述",
    "Enabled": "是否启用",
    "Expression": "表达式",
    "Id": "ID",
    "Label": "标签",
    "Join Verified": "是否验证关联",
    "Method": "关系建立方式",
    "Modified": "修改时间",
    "Modified By": "修改人",
    "Name": "名称",
    "Name Certified": "名称是否已认证",
    "Owner Id": "负责人 ID",
    "PagedListResponse[ColumnAttribute]": "列属性分页响应",
    "PagedListResponse[SqlAttribute]": "SQL 属性分页响应",
    "Queries": "查询",
    "Rationale": "判断理由",
    "Referenced Columns": "引用字段",
    "Related Counts": "关联数量",
    "Related Terms": "关联术语",
    "Relationship Types": "关系类型",
    "Review Status": "复核状态",
    "Sample Values": "示例值",
    "Schema Id": "模式 ID",
    "Schema Names": "模式名称",
    "Semantic Fks": "语义外键",
    "Source": "来源",
    "Source Column": "源字段",
    "Source Column Id": "源字段 ID",
    "Source Column Name": "源字段名称",
    "Source Comment": "来源注释",
    "Source Schema Name": "源模式名称",
    "Source Table Id": "源表 ID",
    "Source Table Name": "源表名称",
    "Sql": "SQL",
    "Sql Attribute Counts": "SQL 属性数量",
    "Sql Id": "SQL ID",
    "SqlAttribute": "SQL 属性",
    "Supplement Id": "补充词汇 ID",
    "Supplement Name": "补充词汇名称",
    "Supplement Notes": "补充词汇注释",
    "SupplementNote": "补充词汇注释",
    "SupplementRef": "补充词汇来源",
    "Text": "正文",
    "Synonyms": "同义词",
    "Table Count": "表数量",
    "Table Id": "表 ID",
    "Table Name": "表名称",
    "TableExplorationDetails": "表探索详情",
    "TableExplorationTerm": "表关联术语",
    "TableSqlQuery": "表相关 SQL 查询",
    "TableSemanticFk": "表语义外键",
    "Target Column Id": "目标字段 ID",
    "Target Column Name": "目标字段名称",
    "Target Schema Name": "目标模式名称",
    "Target Table Id": "目标表 ID",
    "Target Table Name": "目标表名称",
    "Tables": "表",
    "TagChip": "标签摘要",
    "Tags": "标签",
    "Term": "术语",
    "Term Id": "术语 ID",
    "Term Name": "术语名称",
    "TermCountEntry": "术语数量明细",
    "TermDetail": "术语详情",
    "TermListItem": "术语列表项",
    "TermSummary": "术语摘要",
    "TermTable": "术语关联表",
    "Terms": "术语",
    "Terms Total": "术语总数",
    "TermsPageResponse": "术语分页响应",
    "Total": "总数",
    "Use In Join Paths": "是否用于关联路径",
    "Vector Distance": "向量距离",
    "ZoneChip": "数据域摘要",
    "Zones": "数据域",
}

OUTPUT_SCHEMA_DESCRIPTIONS_ZH = {
    "A note the digest of a Supplement put on a table or a column.\n\n``supplement_name`` is null once the Supplement is deleted and before the\nnext compile removes its notes. ``table_name`` is set on a Term's notes,\nwhich are on its tables, and ``column_name`` on a table's notes that are\non one of its columns. ``id`` is what removing the note names.": "补充词汇生成的表或列注释。词汇删除后、下次编译清理前，supplement_name 为空。术语页显示来源表名，表页上的列注释显示列名。移除注释时使用注释 ID。",
    "The Supplement a SqlAttribute was drafted from; ``name`` is null once it is deleted.": "生成 SQL 属性草稿的补充词汇。词汇删除后名称为空。",
    "A SqlAttribute with its owning Term and the SQL text behind it.\n\n``zones`` and ``supplement`` are resolved only by the single-attribute\nread; ``sql_id`` and ``database_name`` only by the create/update writes.\n``supplement`` is the Supplement whose digest wrote the attribute, until a\nperson certifies or edits it.": "SQL 属性、所属术语和 SQL 内容。单条读取时返回数据域和生成草稿的补充词汇。人工编辑或认证后不再关联该词汇。仅创建或更新时返回 SQL ID 和数据库名。",
    "One Term with the tables that represent it and its related terms.\n\n``tags`` is resolved here and on the paged list. The list reads them once\nfor the page, which is what its cards draw. ``supplement_notes`` are the\nnotes on its tables.": "术语及其对应表、关联术语和表上的补充词汇注释。详情页和分页列表均提供标签，列表一次读取整页的标签供卡片使用。",
    "Original comment of a single direct column, for display only when the attribute description is blank.": "直接关联的唯一列的原始注释，仅在属性说明为空时展示。",
    "One semantic FK leaving or reaching a table, and how it was made.\n\nThe edge runs from ``source_column`` to ``target_column``, the column that\nowns the referenced attribute. ``method`` is ``declared`` (a database\nconstraint), ``llm_pick`` (the model's pick among vector-search hits, not\nchecked against values), ``value_confirmed`` (a vector-search hit whose key\nholds the FK's values), ``value_match`` (the model's pick among keys\nfound by values alone), ``meaning_judged`` (the values matched only\nbecause the key holds nearly every value in the FK's range, so the model\njudged names and descriptions alone) or ``extension_key`` (the model\njudged the source table an extension of the target's, and demoted its\nkey to reference it). ``containment`` is the share of the\nFK's compared values found in the key, ``vector_distance`` the chosen\nhit's retriever distance, ``join_verified`` whether joining the two\ncolumns returned a row, and ``rationale`` the model's stated reason. Each\nis ``None`` when it was not measured or the edge predates them.\n``data_backed`` is whether the data backs the edge: false for\n``llm_pick``, ``meaning_judged`` and an edge with no method, even when\n``join_verified`` is true, since one shared value is not a key\nrelationship. The SQL agent is shown join routes over the first two as\nunverified.": "表之间的语义外键及其来源。method 标识数据库约束、模型选择或字段值验证等方式；containment 是值包含比例，vector_distance 是语义距离，join_verified 表示实际关联是否有结果，rationale 是模型判断理由。data_backed 表示是否有充分数据支持；仅有一个重合值不能证明键关系，未验证的模型判断应谨慎使用。历史数据或未测量字段可能为空。",
    "The table-detail modal: its SQL queries, one page of its Terms, and\nthe semantic FKs leaving or reaching it (outgoing first, capped).": "表详情包含 SQL 查询、一页关联术语和与该表有关的语义外键；优先返回该表指向外部的关系，结果有数量上限。",
    "One semantic FK leaving or reaching a table, and how it was made.\n\nThe edge runs from ``source_column`` to ``target_column``, the column that\nowns the referenced attribute. ``method`` is ``declared`` (a database\nconstraint), ``llm_pick`` (the model's pick among vector-search hits, not\nchecked against values), ``value_confirmed`` (a vector-search hit whose key\nholds the FK's values), ``value_match`` (the model's pick among keys\nfound by values alone), ``meaning_judged`` (the values matched only\nbecause the key holds nearly every value in the FK's range, so the model\njudged names and descriptions alone) or ``extension_key`` (the model\njudged the source table an extension of the target's, and demoted its\nkey to reference it). ``containment`` is the share of the\nFK's compared values found in the key, ``vector_distance`` the chosen\nhit's retriever distance, ``join_verified`` whether joining the two\ncolumns returned a row, and ``rationale`` the model's stated reason. Each\nis ``None`` when it was not measured or the edge predates them.": "一条连接源字段和目标属性所属字段的语义外键及其证据。method 表示关系来自数据库约束、模型选择、值匹配确认、仅按值匹配、含义判断或扩展表判断。containment 是源值在目标键中的包含比例，vector_distance 是匹配向量距离，join_verified 表示关联是否返回过数据，rationale 是模型理由；未测量或历史记录的字段可为空。",
    "A ColumnAttribute of a Term.\n\n``primary_column`` is the HAS_ATTRIBUTE owner and ``referenced_columns``\nthe SEMANTIC_FK sources; ``supplement_notes`` are the notes on the\nprimary column. All three are absent from the patch response, which\nechoes only the fields it wrote.": "术语的列属性。primary_column 是直接关联的主列，referenced_columns 是通过语义外键关联的列，supplement_notes 是主列上的补充词汇注释。局部更新只返回写入的字段，省略上述三项。",
    "A Term as it appears in the paged ``/terms`` list.\n\n``tags`` travels with the page so a card can show its chips without a\nsecond read. An untagged term is an empty list, not a missing field.": "分页 ``/terms`` 列表中的术语。``tags`` 随页面返回，使卡片无需再次读取即可显示标签。没有标签时该字段是空列表。",
    "A Term linked to a table, with the relationship kind(s) reaching it.\n\n``relationship_types`` names how this term connects to the table —\n``REPRESENTS`` directly, and/or ``HAS_ATTRIBUTE``/``SEMANTIC_FK`` via one\nof its columns — the same way ``ExplorationEdge``/``GraphLink`` name\ntheirs, so a client can label the connection the same way it would read\nin the graph itself.": "与表关联的术语及其关系类型。``relationship_types`` 说明术语与表的连接方式，``REPRESENTS`` 表示直接连接，``HAS_ATTRIBUTE`` 和 ``SEMANTIC_FK`` 表示通过字段连接。名称与 ``ExplorationEdge`` / ``GraphLink`` 一致，客户端可按图中的方式标记关系。",
    "A column with the catalog path ids needed to navigate to it.": "包含目录路径 ID 的字段，可用于定位该字段。",
    "A stored SQL query that references the table.\n\n``sql`` is nullable: unlike the other Sql reads in ``semanexus/dal/exploration``\nthis query has no ``_NON_EMPTY_SQL`` filter, so a Sql node with a null or\nblank ``sql_full_query`` reaches the response. Declaring it required would\nturn that row into a 500 for the whole table-detail modal.": "引用该表的已保存 SQL 查询。``sql`` 可为空，因为此查询未使用 ``semanexus/dal/exploration`` 中其他 SQL 读取所用的 ``_NON_EMPTY_SQL`` 过滤条件，``sql_full_query`` 为空或空白的节点也可能返回。若将其声明为必填，该行会使整个表详情请求返回 500。",
    "A table that REPRESENTS a Term, with its catalog path ids.": "以 REPRESENTS 关系表示术语的表及其目录路径 ID。",
    "A tag as rendered beside the object it labels.\n\nDeliberately narrower than :class:`Tag`: a chip needs the name to show and\nthe id to remove itself by, and the timestamps describe the tag rather than\nthe labelling, so carrying them on every chip of every row would say\nnothing the tag's own page does not say better.\n\nHere rather than with the tag models below because every taggable thing\ncarries it, and the catalog ones are modelled before the tags themselves.": "对象旁展示的标签摘要。它比 :class:`Tag` 精简，显示使用名称，移除使用 ID。时间戳描述的是标签本身，并未在每个摘要中重复提供。所有可标记对象都使用该摘要，因此它定义在标签模型之前。",
    "A zone as rendered next to something else it grants access to.\n\n``enabled`` is false for a zone whose ``Zone`` label was swapped for\n``disableZone``; those are returned to admins only.": "对象旁展示的访问数据域摘要。当数据域的 ``Zone`` 标签被替换为 ``disableZone`` 时，``enabled`` 为 false，此类数据域仅返回给管理员。",
    "One page of the Terms list with its per-term count breakdowns.\n\n``total`` counts every matching term; the count lists cover only the\nterms on this page when a limit was given.": "术语列表的一页及每个术语的数量明细。``total`` 是全部匹配术语数；设置分页限制时，数量明细只覆盖当前页。",
    "The table-detail modal: its SQL queries and one page of its Terms.": "表详情中的 SQL 查询及一页关联术语。",
    "The three fields every Term projection carries.": "所有术语投影均包含的三个字段。",
    "``{term_id, count}`` — one per-term breakdown row. Zeroes are omitted.": "``{term_id, count}`` 表示一条术语数量明细，数量为零时省略。",
}


def localize_schema(schema: dict, locale: Locale, *, output: bool = False) -> dict:
    """Translate metadata in an instance-owned schema without changing its fields."""
    if locale != "zh-CN":
        return schema
    for name, field in schema.get("properties", {}).items():
        if output:
            if name in OUTPUT_LABELS_ZH:
                field["description"] = OUTPUT_LABELS_ZH[name]
        elif name in PARAMETER_LABELS_ZH:
            title, description = PARAMETER_LABELS_ZH[name]
            field["title"] = title
            if description is not None:
                field["description"] = description
    return schema


def localize_generated_output_schema(schema: dict, locale: Locale) -> dict:
    """Translate known OpenAPI schema metadata without touching values or examples."""
    if locale != "zh-CN":
        return schema

    def visit(node: object) -> None:
        if not isinstance(node, dict):
            return
        title = node.get("title")
        if isinstance(title, str) and title in OUTPUT_SCHEMA_TITLES_ZH:
            node["title"] = OUTPUT_SCHEMA_TITLES_ZH[title]
        description = node.get("description")
        if (
            isinstance(description, str)
            and description in OUTPUT_SCHEMA_DESCRIPTIONS_ZH
        ):
            node["description"] = OUTPUT_SCHEMA_DESCRIPTIONS_ZH[description]
        for key in ("properties", "$defs", "definitions", "patternProperties"):
            children = node.get(key)
            if isinstance(children, dict):
                for child in children.values():
                    visit(child)
        for key in ("items", "additionalProperties", "not", "if", "then", "else"):
            visit(node.get(key))
        for key in ("anyOf", "allOf", "oneOf", "prefixItems"):
            children = node.get(key)
            if isinstance(children, list):
                for child in children:
                    visit(child)

    visit(schema)
    return schema


READINESS_MESSAGES_ZH = {
    "A database connection is configured, but live SQL connectivity has not been checked.": "已配置数据库连接，但尚未验证实际 SQL 连通性。",
    "Whether a connection is configured through the environment could not be checked.": "无法检查是否通过环境变量配置了数据库连接。",
    "This account is not permitted to use chat on this deployment (/api/semantic-compilation/status returned 403), so it cannot ask questions here regardless of how the deployment is set up. Ask an administrator for chat access.": "此账户无权在本实例使用对话（/api/semantic-compilation/status 返回 403），因此无法提问。请联系管理员开通对话权限。",
    "Could not read whether the semantic layer is compiled (/api/semantic-compilation/status was unreadable). SemaNexus may be starting up or partially deployed.": "无法读取语义层是否已编译（/api/semantic-compilation/status 不可读取）。SemaNexus 可能正在启动或部署尚未完成。",
    "The semantic layer has not been compiled, so there is no glossary to resolve a question against. Compile it in the SemaNexus UI; nothing can be asked of the data until it finishes.": "语义层尚未编译，无法通过术语表理解问题。请在 SemaNexus 界面中执行编译，完成后才能提问。",
    "Whether a live database connection exists could not be checked: this account is not permitted to read /api/connections, which is often admin-only. Questions can still be asked; if one comes back empty, a missing connection is a likely cause.": "无法检查是否存在可用数据库连接：此账户无权读取 /api/connections，该接口通常仅对管理员开放。仍可提问，若答案为空，可能是缺少连接。",
    "Could not read the configured connections (/api/connections was unreadable), so it is unknown whether SQL can execute.": "无法读取已配置的连接（/api/connections 不可读取），因此无法确认 SQL 能否执行。",
    "No database connection is configured, so generated SQL cannot execute. Questions will still be accepted and will still cost a full agent run before failing with an empty answer. Add a connection in the SemaNexus UI.": "尚未配置数据库连接，生成的 SQL 无法执行。问题仍会被接收并运行完整智能体，随后返回空答案。请在 SemaNexus 界面添加连接。",
    "Whether any database has been ingested could not be checked: this account is not permitted to read /api/datasources/dbs. Questions can still be asked.": "无法检查是否已采集数据库：此账户无权读取 /api/datasources/dbs。仍可提问。",
    "Could not read the catalog (/api/datasources/dbs was unreadable), so it is unknown whether any data has been ingested.": "无法读取数据目录（/api/datasources/dbs 不可读取），因此无法确认是否已采集数据。",
    "No database has been ingested, so there is nothing for a question to reach. A connection can exist before its catalog does: ingestion runs after the connection is saved, and an unfinished or failed ingest leaves the catalog empty. Check the ingestion service, or re-save the connection in the SemaNexus UI.": "尚未采集数据库，问题没有可查询的数据。连接保存后才会开始采集，采集未完成或失败时目录仍为空。请检查采集服务，或在 SemaNexus 界面重新保存连接。",
}
