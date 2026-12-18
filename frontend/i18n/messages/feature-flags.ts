// SPDX-License-Identifier: Apache-2.0

const messages: Record<string, string> = {
	'Writes dated notes on each past conversation when its memory is built, and lets the agent list its subjects, outline and notes before searching it.':
		'构建对话记忆时生成带日期的笔记，供智能体在检索前查看主题、提纲和笔记。',
	Management: '功能管理',
	'Catalog Ingest': '数据接入',
	'Semantic Layer': '语义层',
	Agent: '智能体',
	"Turn features on or off for the whole instance. A change is saved immediately and overrides the deployment's environment and defaults.":
		'管理整个实例的功能开关。修改会立即保存，并优先于环境变量和默认设置。',
	'Failed to update {name}. Please try again.': '更新{name}失败，请重试。',
	'{name} enabled.': '已启用{name}。',
	'{name} disabled.': '已关闭{name}。',
	'When enabled, the ingestion service compiles the semantic layer for every connected database on startup and once every 24 hours. Enabling it also triggers a compilation run immediately.':
		'启用后，服务启动时及之后每 24 小时会为已连接的数据源编译语义层；启用时也会立即触发一次编译。',
	'Deletes the semantic layer for every database, and rebuild it from scratch.':
		'删除所有数据库的语义层，并从头重新构建。',
	'A generated SQL query is cancelled after this many seconds ({min}–{max}, default {default}).':
		'自动生成的 SQL 查询超过此秒数后取消（{min}–{max}，默认 {default} 秒）。',
	'Data Profiling': '数据剖析',
	'Records whether each column is unique, and its distinct ratio.':
		'记录各列是否唯一及其不同值比例。',
	'Columns Sample Values': '列样本值',
	'Captures sample values per column for descriptions and enum-like fields.':
		'采集各列的样本值，用于描述和枚举字段识别。',
	'Distinct Column Sample Values': '列不同值采样',
	'Captures the distinct value set per column to detect enum-like fields.':
		'采集列的不同值集合，用于识别枚举字段。',
	'Description Generation': '描述生成',
	'LLM writes descriptions for tables and columns.': '使用模型生成表和列的描述。',
	'Date Time Fields - Date Format': '日期时间格式识别',
	'Detects date/time columns and infers their stored format.': '识别日期时间列并推断其存储格式。',
	'PII Detection': '个人敏感信息识别',
	'Rules-first classification of columns as PII, with an LLM fallback.':
		'优先使用规则识别敏感信息，必要时调用模型。',
	'SQL Attribute - Table Aggregations': 'SQL 属性：表聚合',
	'Rolls table field formulas into common ontology-level aggregations.':
		'根据表字段生成常用的语义聚合属性。',
	'SQL Attribute Based on SQL History': '基于 SQL 历史生成属性',
	"Builds SQL attributes from users' SQL history.": '根据用户的 SQL 历史生成 SQL 属性。',
	'Junction Tables Identification': '关联表识别',
	'Detects many-to-many junction tables.': '识别多对多关联表。',
	'Bridge Tables to SQL Attribute': '桥接表生成 SQL 属性',
	'Builds sql attributes for tables with two fk columns.': '为包含两个外键列的表生成 SQL 属性。',
	'Terms Families': '术语族',
	'Groups terms by common structure.': '根据共同结构对术语分组。',
	'Validate Semantic Foreign Keys Relations': '验证语义外键关系',
	'Queries the warehouse to confirm inferred foreign keys: value probes on key columns and a join check before an inferred FK is stored.':
		'查询数据源验证推断的外键，包括检查关键列的值和执行连接验证。',
	'Custom Analysis': '自定义分析',
	'SQL snippets across tables.': '支持跨表 SQL 分析。',
	'Master switch for running semantic compilation at all.': '控制是否运行语义编译。',
	'Visualize Query Results': '查询结果可视化',
	'Graph, indicator and table views of the sql result.': '以图表、指标和表格展示 SQL 查询结果。',
	'Kumo Prediction': 'Kumo 预测',
	'Allow predictive questions when a KumoRFM endpoint is configured.':
		'配置 KumoRFM 服务地址后允许预测问题。',
	'Verify Conversation Memory': '验证会话记忆',
	'Double-checks memory built from past conversations against the original turns. Slower builds.':
		'将历史会话生成的记忆与原始对话核对；构建会更慢。',
};

export default messages;
