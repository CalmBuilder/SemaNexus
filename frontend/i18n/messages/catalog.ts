// @Time    : 2026/12/02 11:57
// @Author  : zhanglp8181
// @File    : catalog.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

export default {
	'Leave empty to ingest only the connecting user’s own schema.':
		'留空时只采集连接用户自己的模式。',
	'Only this user’s own schema is ingested unless you pick other schemas in the next step.':
		'除非在下一步选择其他模式，否则只采集当前用户自己的模式。',
	'Service Name': '服务名',
	'The service name of the database or pluggable database, not a SID. Requires Oracle Database 12.1 or later.':
		'数据库或可插拔数据库的服务名，不是 SID。需要 Oracle Database 12.1 或更高版本。',
	'Set tcps to connect over TLS. The server certificate is always verified, and a TLS connection that fails verification fails rather than falling back to tcp.':
		'设置 tcps 可使用 TLS 连接。系统始终验证服务器证书，验证失败时不会降级为普通 TCP。',
	'CA Certificate (PEM or DER)': 'CA 证书（PEM 或 DER）',
	'Only with tcps. Upload the CA that signed the server certificate when it is not publicly trusted. Leave empty to use the system trust store.':
		'仅用于 tcps。如果服务器证书未受公开信任，请上传签发它的 CA 证书；留空则使用系统信任库。',
	'Server Certificate DN': '服务器证书 DN',
	'Only with tcps, when the certificate does not name the host you connect to. The certificate subject must then match this DN exactly.':
		'仅用于 tcps，且证书未包含连接主机名的情况；证书主题必须与此 DN 完全一致。',
	'SQL Endpoint': 'SQL 终结点',
	'Client ID': '客户端 ID',
	'Client Secret': '客户端密钥',
	'Warehouse or Lakehouse': '仓库或湖仓',
	'Tenant ID': '租户 ID',
	'Fetch Entra Token in Process': '在进程内获取 Entra 令牌',
	'Ingest Query History': '采集查询历史',
	'The SQL connection string from the warehouse or lakehouse settings. Uses TLS.':
		'填写仓库或湖仓设置中的 SQL 连接地址，连接使用 TLS。',
	'Leave empty to use the port in the SQL endpoint, or 1433 if none is specified.':
		'留空时使用 SQL 地址中的端口；地址中也未指定时使用 1433。',
	'The application (client) ID of an Entra ID service principal with the Viewer role on the workspace.':
		'填写在工作区具有查看者角色的 Entra ID 服务主体的应用（客户端）ID。',
	'The Entra ID directory (tenant) ID. Required only when fetching the token in process.':
		'Entra ID 目录（租户）ID，仅在进程内获取令牌时必填。',
	'Acquire the access token with azure-identity and pass it to the driver, instead of letting the ODBC driver sign in as the service principal.':
		'通过 azure-identity 获取访问令牌并传给驱动，而不是由 ODBC 驱动使用服务主体登录。',
	'Off by default. Query Insights can include other users’ SQL and sensitive literal values, which are stored in the catalog and used in embeddings. Schema and table filters do not restrict this history.':
		'默认关闭。查询历史可能包含其他用户的 SQL 和敏感字面值，系统会保存到目录并用于向量化；模式和表过滤条件不限制这些历史。',
	'Source schema changed': '源数据结构已变化',
	'A column this attribute was certified against was renamed, retyped, moved or relinked, or its source was reset. Check it against the current schema, then certify it again.':
		'该属性认证时关联的列已改名、改类型、移动或重新关联，或者数据源已重置。请核对当前结构后重新认证。',
	'This attribute is no longer linked to a column: the source dropped or renamed it, or a model import removed the link. Link it again by re-ingesting or compiling the source, or importing a model that declares it, then certify it again.':
		'该属性已不再关联列：源列可能被删除、改名，或导入模型时移除了关联。请重新接入或编译数据源，或导入包含此关联的模型，然后重新认证。',
	Actions: '操作',
	Name: '名称',
	Token: '令牌',
	Created: '创建时间',
	'Last Used': '上次使用',
	Expires: '有效期',
	'Never expires': '永不过期',
	'Never used': '从未使用',
	'30 days': '30 天',
	'90 days': '90 天',
	'1 year': '1 年',
	Unnamed: '未命名',
	token: '令牌',
	'Revoke {name}': '撤销 {name}',
	'API Tokens': 'API 令牌',
	'Call the SemaNexus API from scripts without signing in. A token acts as you — it can do exactly what your account can, and nothing more.':
		'使用令牌可在脚本中调用 SemaNexus API，无需登录。令牌拥有与您的账户相同的权限。',
	'New Token': '新建令牌',
	'Copy your token now': '请立即复制令牌',
	'SemaNexus stores only a hash of the token, so this is the only time it can be shown. Send it in the x-api-key header.':
		'系统只保存令牌的哈希值，此令牌仅显示一次。调用时请通过 x-api-key 请求头发送。',
	Done: '完成',
	'Loading…': '正在加载…',
	'No API Tokens Yet': '尚未创建 API 令牌',
	'Create one to authenticate scripts and scheduled jobs against the SemaNexus API.':
		'创建令牌以供脚本和定时任务调用 SemaNexus API。',
	'New API token': '新建 API 令牌',
	'nightly-report script': '例如：每日报表脚本',
	Cancel: '取消',
	'Creating…': '正在创建…',
	'Create token': '创建令牌',
	'Revoke Token': '撤销令牌',
	'Any script using {name} will stop working immediately. This cannot be undone.':
		'使用 {name} 的脚本将立即停止工作。此操作无法撤销。',
	'this token': '此令牌',
	Revoke: '撤销',
	'Failed to load API tokens.': '加载 API 令牌失败。',
	'Give the token a name so you can recognise it later.': '请为令牌命名，方便以后识别。',
	'Failed to create the token.': '创建令牌失败。',
	'Failed to revoke the token.': '撤销令牌失败。',
	Timestamp: '时间',
	User: '用户',
	Source: '来源',
	Question: '问题',
	Reasoning: '推理过程',
	SQL: 'SQL',
	Analytics: '使用分析',
	'Preparing download…': '正在准备下载…',
	Download: '下载',
	'Loading analytics': '正在加载统计数据',
	'No Analytics Recorded Yet': '暂无统计记录',
	'Analytics are captured automatically when you send messages in a conversation.':
		'发送对话消息后，系统会自动记录统计数据。',
	"Couldn't load analytics": '无法加载统计数据',
	"Couldn't download analytics": '无法下载统计数据',
	'Failed to load analytics': '加载统计数据失败',
	'Failed to download analytics': '下载统计数据失败',
	Edit: '编辑',
	Remove: '移除',
	'Actions for {name}': '{name} 的操作',
	'Authenticate as Signed-In User': '以当前登录用户身份认证',
	'Chat runs SQL with each user’s own Databricks privileges.':
		'对话查询使用各用户自己的 Databricks 权限执行 SQL。',
	'Chat runs SQL with this connection’s stored access token.':
		'对话查询使用此连接保存的访问令牌执行 SQL。',
	'No Results': '没有结果',
	Retry: '重试',
	'No Connections Created Yet': '尚未创建连接',
	'Create New Connection': '创建新连接',
	'Remove Connection': '移除连接',
	'Are you sure you want to remove {name}? The connection goes away immediately; its ingested data is cleaned up in the background. This action cannot be undone.':
		'确定要移除 {name} 吗？连接会立即移除，已采集的数据将在后台清理。此操作无法撤销。',
	'Failed to update connection.': '更新连接失败。',
	'Failed to delete connection.': '删除连接失败。',
	'Select Connector': '选择连接器',
	Connect: '连接',
	'Select Schemas': '选择模式',
	'Leave empty to ingest all schemas.': '留空表示采集所有模式。',
	'Connection test failed.': '连接测试失败。',
	'Connection successful.': '连接成功。',
	'Connection must be tested before saving.': '保存前必须测试连接。',
	'Connection must be tested before creating.': '创建前必须测试连接。',
	'Failed to update the connection.': '更新连接失败。',
	'Failed to create the connection.': '创建连接失败。',
	Back: '返回',
	Save: '保存',
	Create: '创建',
	Next: '下一步',
	'Edit {name}': '编辑 {name}',
	'Loading connection': '正在加载连接',
	'Connect to {name}': '连接到 {name}',
	'Leave empty to keep the stored value.': '留空以保留已保存的值。',
	'Test Connection…': '正在测试连接…',
	'Test Connection': '测试连接',
	'Loaded {size} KB': '已加载 {size} KB',
	'No Databases to Select': '没有可选的数据库',
	'No databases were discovered for this connection. You can still create it and run ingest later.':
		'此连接没有发现数据库。您仍可创建连接，稍后再执行采集。',
	'Select databases or schemas to include in the catalog.': '选择要加入目录的数据库或模式。',
	'Server Hostname': '服务器主机名',
	'HTTP Path': 'HTTP 路径',
	'Access Token': '访问令牌',
	Catalog: '数据目录',
	Schema: '模式',
	Host: '主机',
	Port: '端口',
	Password: '密码',
	Database: '数据库',
	Account: '账户',
	Warehouse: '计算仓库',
	'Private Key (PEM)': '私钥（PEM）',
	'Private Key Passphrase': '私钥口令',
	Protocol: '协议',
	'Generate Token Client ID': '生成令牌的客户端 ID',
	'Generate Token Client Secret': '生成令牌的客户端密钥',
	'Generate Token URL': '生成令牌的 URL',
	'Truststore (JKS)': '信任库（JKS）',
	'Truststore Password': '信任库密码',
	'Connection Name': '连接名称',
	'Billing Project': '计费项目',
	Authentication: '认证方式',
	'Service Account Key': '服务账号密钥',
	'Application Default Credentials (ADC)': '应用默认凭证（ADC）',
	'Service Account JSON': '服务账号 JSON',
	Datasets: '数据集',
	Location: '区域',
	'Table Allowlist (Regex)': '数据表允许列表（正则表达式）',
	'Table Denylist (Regex)': '数据表排除列表（正则表达式）',
	'Authenticate as Signed-In User (SSO)': '以当前登录用户身份认证（SSO）',
	'Leave Empty to Choose from a List': '留空以从列表选择',
	'Leave Empty to Ingest Every Table': '留空以采集所有表',
	'Leave Empty to Exclude Nothing': '留空表示不排除任何表',
	'Ingest only this schema. The connection test verifies it exists, and the schema selection step is skipped. Leave empty to pick schemas from a list instead.':
		'只采集此模式。连接测试会验证其是否存在，并跳过模式选择步骤。留空则可从列表选择。',
	'Chat queries run with the signed-in user’s own Databricks privileges instead of the access token above. Requires a Databricks federation policy trusting your SSO issuer. Ingestion always uses the access token.':
		'对话查询使用当前登录用户的 Databricks 权限。需要配置 Databricks 联合策略以信任您的 SSO 身份提供方。数据采集始终使用上述访问令牌。',
	'Leave empty and paste a private key below if the account enforces MFA, which blocks password sign-in for unattended services.':
		'如果账户启用了多因素认证并禁止无人值守服务使用密码登录，请留空并在下方粘贴私钥。',
	'Key-pair authentication. Paste the full PEM for a key registered on the Snowflake user. Used instead of a password.':
		'密钥对认证。请粘贴为 Snowflake 用户注册的完整 PEM 私钥。',
	'Only needed if the private key above is encrypted.': '仅当上方私钥已加密时需要填写。',
	'The SSA client ID for a service account, or your account name when using a pasted token.':
		'服务账号的 SSA 客户端 ID，或使用粘贴令牌时的账户名。',
	'The SSA client secret when a token URL is set below, otherwise a JWT copied from the data platform profile page.':
		'填写下方令牌 URL 时，输入 SSA 客户端密钥。否则输入从数据平台个人资料页复制的 JWT。',
	'Enables service-account auth. Tokens expire hourly, so this lets the connector mint fresh ones instead of failing after an hour.':
		'启用服务账号认证。令牌每小时过期，配置后连接器可以自动获取新令牌。',
	'Upload the CA truststore. Needed when the server does not already trust the internal CA.':
		'上传 CA 信任库。服务器尚未信任内部 CA 时需要此文件。',
	'On an unauthenticated cluster this is only the identity Trino records against the query.':
		'对于无需认证的集群，此值仅作为 Trino 记录的查询身份。',
	'Leave empty for an unauthenticated cluster. A password switches the connection to HTTPS, which Trino requires before it will accept one.':
		'无需认证的集群请留空。填写密码后将使用 HTTPS，Trino 要求通过 HTTPS 传输密码。',
	'Ingest only this schema. Leave empty to pick schemas from a list instead.':
		'只采集此模式。留空则可从列表选择。',
	'A pasted ClickHouse Cloud endpoint may include https://; the scheme is kept as the transport.':
		'可粘贴包含 https:// 的 ClickHouse Cloud 端点，协议将用于连接。',
	'The HTTP interface: 8123 by default, 8443 on ClickHouse Cloud.':
		'HTTP 接口端口，默认为 8123，ClickHouse Cloud 为 8443。',
	'Leave empty to connect as the server default user.': '留空以使用服务器默认用户连接。',
	'ClickHouse has no schema below the database, so one connection covers one database. Add a second connection for a second database.':
		'ClickHouse 数据库下没有模式层级，一个连接对应一个数据库。如需连接其他数据库，请新增连接。',
	'Leave empty to infer from the port: https on 443 and 8443, http otherwise. Set https explicitly for a TLS listener on any other port — unlike Trino, a password alone does not imply TLS here.':
		'留空时按端口推断，443 和 8443 使用 HTTPS，其他端口使用 HTTP。其他端口的 TLS 服务需要明确指定 HTTPS。',
	'Unique name used to identify and route this connection.': '用于识别和路由此连接的唯一名称。',
	'Google Cloud project billed for BigQuery queries.':
		'承担 BigQuery 查询费用的 Google Cloud 项目。',
	'ADC uses the identity of the backend process, container, or pod—not the browser user.':
		'ADC 使用后端进程、容器或 Pod 的身份。',
	'Paste the full JSON key for a dedicated service account.':
		'粘贴专用服务账号的完整 JSON 密钥。',
	'One fully qualified project.dataset per line. Commas are also accepted.':
		'每行填写一个完整的 project.dataset，也可用逗号分隔。',
	'Optional BigQuery processing location, for example US or EU.':
		'可选的 BigQuery 处理区域，例如 US 或 EU。',
	'Ingest only tables whose name matches. Unanchored and case-sensitive, so "fact_" matches "fact_sales"; anchor with ^ and $ for an exact name.':
		'只采集名称匹配的表。匹配区分大小写且默认匹配任意位置，例如 fact_ 可匹配 fact_sales。使用 ^ 和 $ 可以精确匹配。',
	'Skip tables whose name matches, even if the allowlist also matches them. Use this for relations the warehouse lists but cannot actually read, such as a broken Distributed table or a Kafka queue.':
		'跳过名称匹配的表，即使该表也匹配允许列表。可用于排除数据仓库列出但无法读取的表。',
	'Deselect All': '取消全选',
	'Select All': '全选',
	All: '全部',
	None: '无',
	Filtered: '已筛选',
	'Selected ({count})': '已选（{count}）',
	'Filter by object type': '按对象类型筛选',
	'Filter By': '筛选条件',
	'Could not load tags': '无法加载标签',
	'Loading tags…': '正在加载标签…',
	'No tags exist yet': '暂无标签',
	'No tag matches this search': '没有匹配的标签',
	'Filter by tag': '按标签筛选',
	'Search tags…': '搜索标签…',
	'Search tags': '搜索标签',
	'(Blanks)': '（无标签）',
	Filters: '筛选条件',
	'Reset All ({count})': '全部重置（{count}）',
	Objects: '对象',
	Tags: '标签',
	Data: '数据',
	'Search In Description': '搜索描述',
	'Search in description': '在描述中搜索',
	'Could not load databases': '无法加载数据库',
	'Loading databases…': '正在加载数据库…',
	'No databases are connected': '尚未连接数据库',
	'Filter by database or schema': '按数据库或模式筛选',
	'Search Is Unavailable': '搜索暂不可用',
	'Try Again': '重试',
	'No Results Match Your Search': '没有找到匹配的结果',
	'Search SemaNexus': '搜索 SemaNexus',
	"Don't give up, search harder!": '请尝试调整搜索条件。',
	'Find terms, attributes, analyses and catalog objects by name, description or synonym.':
		'按名称、描述或同义词查找术语、属性、分析和目录对象。',
	'Request failed': '请求失败',
	'Run a search before saving a rule.': '保存规则前请先执行搜索。',
	'A search for untagged objects cannot be saved as a rule.':
		'搜索未标记对象的条件无法保存为规则。',
	'Failed to save the rule.': '保存规则失败。',
	Discovery: '发现',
	'Discovery filters': '发现筛选条件',
	'Expand filters': '展开筛选条件',
	'Collapse filters': '收起筛选条件',
	'Search…': '搜索…',
	Apply: '应用',
	Reset: '重置',
	'A search for untagged objects cannot be saved as a rule':
		'搜索未标记对象的条件无法保存为规则。',
	'These results cannot carry tags, so a rule cannot be saved from them':
		'这些结果不能添加标签，无法保存为规则。',
	'Result counts are unavailable.': '无法获取结果数量。',
	'Viewing the top {count} results. Try filtering for more accurate results.':
		'当前显示前 {count} 条结果。请尝试筛选以获得更准确的结果。',
} satisfies Record<string, string>;
