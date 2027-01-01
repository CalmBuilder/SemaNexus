// SPDX-License-Identifier: Apache-2.0
const documents = {
	or: '或',
	'Documents are shared with file managers and are not checked for personal information. Only recognized JSON transcripts become personal memories.':
		'普通文档对有文件管理权限的用户共享，不会自动检查个人信息。只有识别为 JSON 对话的文件才归入个人会话记忆。',
	'Try asking': '试试这样问',
	'Conversation transcript': '对话记录',
	'No matching chats': '未找到匹配的会话',
	'Nothing matches your search.': '没有与搜索条件匹配的会话。',
	'Clear search': '清除搜索',
	'Answer table': '回答表格',
	Export: '导出',
	'Download the chart as PDF or CSV': '导出图表为 PDF 或 CSV',
	'Drag across the chart to zoom into a range.': '在图表上拖动可放大选定范围。',
	'Reset zoom': '重置缩放',
	'Fit to data': '适应数据范围',
	'{value} exact': '精确值 {value}',
	'Upload documents to index their contents or JSON transcripts to build conversation memory.':
		'上传文档可为内容建立索引，上传 JSON 对话记录可用于会话记忆。',
	'Each message needs a role and content. Upload up to {count} files at a time.':
		'每条消息需包含角色（role）和正文（content）。每次最多上传 {count} 个文件。',
	'Uploaded {total} file(s). Processing continues in the background.':
		'已上传 {total} 个文件，正在后台处理。',
	Queued: '排队中',
	'Reading file': '正在读取文件',
	Indexing: '建立索引中',
	Deleting: '删除中',
	'Delete failed': '删除失败',
	'This is an update. The version it replaces is kept until it is ready.':
		'正在处理更新，处理完成前会保留原版本。',
	'The upload could not be sent.': '无法发送文件。',
	'This exact file is already uploaded. Use Replace to have it read again.':
		'相同文件已上传。选择“替换”可重新解析。',
	'The file is too large. Split it into smaller files and upload them.':
		'文件过大，请拆分后上传。',
	'The file is not valid, or its type is not supported.': '文件无效或格式不受支持。',
	'File processing is not available right now. Try again in a few minutes.':
		'文件处理服务暂时不可用，请稍后重试。',
	'The connection was lost before the upload finished.': '上传尚未完成，连接已中断。',
	'The delete stopped with an error. Delete the file again.': '删除时遇到错误，请重新删除文件。',
	'SSL Mode': 'SSL 模式',
	'Require (encrypted)': '要求加密',
	'Verify full (CA and host name)': '完整验证（CA 和主机名）',
	'HTTP Scheme': 'HTTP 协议',
	'TLS CA Bundle': 'TLS CA 证书包',
	'AWS Region': 'AWS 区域',
	'Data Catalog': '数据目录',
	'Access Key ID': '访问密钥 ID',
	'Secret Access Key': '秘密访问密钥',
	'Session Token': '会话令牌',
	Workgroup: '工作组',
	'Query Result Location': '查询结果位置',
	'Ingest Query History': '接入查询历史',
	'Leave empty to use the pasted port, or the default: 8080 for bare hosts, 443 for HTTPS, 80 for HTTP.':
		'留空时采用粘贴地址中的端口。仅填写主机名时默认使用 8080，HTTPS 默认使用 443，HTTP 默认使用 80。',
	'On an unauthenticated cluster this is only the identity recorded against the query.':
		'集群未启用认证时，此名称仅用于记录查询人。',
	'Leave empty for an unauthenticated cluster. A password switches the connection to HTTPS, which is required for password authentication.':
		'集群未启用认证时留空。填写密码后将使用 HTTPS，这是密码认证的必要条件。',
	'Ingest only this schema. Leave empty to pick schemas from a list instead.':
		'仅接入此模式。留空可从列表选择。',
	'The cluster or Serverless workgroup endpoint, without the port.':
		'集群或无服务器工作组的连接地址，无需端口。',
	'Verify full needs the cluster endpoint as Host; a private IP or VPC endpoint fails host-name checks.':
		'完整验证要求主机填写集群端点。私有 IP 或 VPC 端点无法通过主机名验证。',
	'Leave empty to use a pasted URL scheme, or infer HTTPS from a password or port 443 or 8443.':
		'留空时使用粘贴地址中的协议。提供密码或使用 443、8443 端口时推断为 HTTPS。',
	'Optional path to a PEM CA bundle on the SemaNexus server.':
		'可选，填写 SemaNexus 服务器上的 PEM 格式 CA 证书包路径。',
	'The Athena data catalog to read. It is also the name of this connection, so two connections cannot share one.':
		'读取的 Athena 数据目录同时作为连接名称，各连接不能重名。',
	'An IAM access key allowed to run Athena queries and read the Glue Data Catalog and the data in S3. A saved connection never uses the server’s own AWS identity.':
		'填写有权运行 Athena 查询、读取 Glue 数据目录和 S3 数据的 IAM 访问密钥。保存的连接不会使用服务器自身的 AWS 身份。',
	'Only for temporary credentials, whose access key ID starts with ASIA. Entering a new secret access key without a token clears the stored one.':
		'仅用于密钥 ID 以 ASIA 开头的临时凭据。填写新密钥时如未提供令牌，会清除已保存的令牌。',
	'Runs the queries. Athena bills by bytes scanned, so use a dedicated workgroup with a per-query data usage limit.':
		'在此工作组执行查询。Athena 按扫描字节计费，建议使用专用工作组并限制单次查询用量。',
	'Leave empty when the workgroup sets its own location or uses Athena-managed query results.':
		'工作组已设置存储位置或使用 Athena 托管查询结果时留空。',
	'Off by default. A workgroup’s history can include other users’ SQL and sensitive literal values, which are stored in the catalog and used in embeddings. Schema and table filters do not reliably restrict this history.':
		'默认关闭。历史可能包含其他用户的 SQL 和敏感值，会存入目录并用于向量化。模式和表筛选无法可靠限制这些历史。',
	'Ingest only this Glue database. Leave empty to pick databases from a list instead.':
		'仅接入此 Glue 数据库。留空可从列表选择数据库。',
};

export default documents;
