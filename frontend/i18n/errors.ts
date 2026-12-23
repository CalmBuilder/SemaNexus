// @Time    : 2026/12/02 11:57
// @Author  : zhanglp8181
// @File    : errors.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import { LOCALE_COOKIE, resolveLocale, type Locale } from './locale';

const messages: Record<string, string> = {
	"ODBC connection needs exactly one of 'dsn', 'filedsn' or 'driver'":
		'请在 DSN、文件 DSN 和驱动程序中选择一种连接方式。',
	"Set the ODBC password in 'password', not 'attributes'":
		'请将密码填入密码框，不要写入驱动程序属性。',
	"Set the ODBC user in 'user', not 'attributes'":
		'请将用户名填入用户名框，不要写入驱动程序属性。',
	Unauthorized: '请先登录。',
	Forbidden: '您没有权限执行此操作。',
	'Network Error': '网络连接失败，请检查网络或服务状态。',
	'Authenticated user required': '请先登录。',
	'Authenticated conversation required': '请先登录后再访问会话。',
	'You do not have permission to edit this': '您没有权限编辑此内容。',
	'Only admins can perform this action': '只有管理员可以执行此操作。',
	'Rule name is required': '请输入规则名称。',
	'A rule must apply at least one tag': '规则至少需要应用一个标签。',
	'A rule must be attributed to a user': '规则必须关联一个用户。',
	'Zone name is required': '请输入数据域名称。',
	'Tag name is required': '请输入标签名称。',
	'Group name is required': '请输入用户组名称。',
	'User id is required': '缺少用户 ID。',
	'Role must be admin or viewer': '角色必须是管理员或查看者。',
	'No SqlAttribute fields to update': '没有要更新的 SQL 属性字段。',
	'SQL attribute name cannot be blank': 'SQL 属性名称不能为空。',
	'No ColumnAttribute fields to update': '没有要更新的列属性字段。',
	'Column attribute name cannot be blank': '列属性名称不能为空。',
	'ColumnAttribute not found': '未找到列属性。',
	'ColumnAttribute has no owning Column; sample values cannot be updated':
		'该列属性没有关联的列，无法更新样本值。',
	'name and term_id are required when updating SQL expression':
		'更新 SQL 表达式时必须提供名称和术语 ID。',
	'No Term fields to update': '没有要更新的术语字段。',
	'Term name cannot be blank': '术语名称不能为空。',
	'Term not found': '未找到术语。',
	'Semantic compilation administrator required': '需要语义编译管理员权限。',
	'Localization batch not found': '未找到转换批次。',
	'The selected table changed': '所选表已变化，请重新预览。',
	'The catalog changed. Review a new preview before applying, or inspect later edits before rollback.':
		'目录内容已变化。应用前请重新生成预览，回退前请核对后续编辑。',
	'The indexed catalog content changed since this preview was prepared':
		'检索内容已变化，请重新预览。',
	'A conflicting catalog or search index edit occurred':
		'目录或检索索引存在并发修改，请重新检查。',
	'Unable to prepare or restore the search index': '无法准备或恢复检索索引。',
	'The search index changed after this batch': '本批次之后检索索引已变化，请先核对。',
	'A localized object no longer exists': '本批次涉及的对象已不存在，无法安全回退。',
	'An indexed object no longer exists': '本批次涉及的检索对象已不存在，请先核对。',
	'The indexed catalog content changed during apply': '应用时检索内容发生变化，请重新预览。',
	'A localized field or its indexed dependencies changed after this batch':
		'本批次的内容、认证状态或相关检索内容已被修改，请先核对，避免覆盖后续编辑。',
	'Connection not found': '未找到连接。',
	'Database name is required': '请输入数据库名称。',
	"A connection's database name cannot be changed": '连接的数据库名称无法更改。',
	"A connection's type cannot be changed": '连接的类型无法更改。',
	'BigQuery credentials are not a valid JSON key': 'BigQuery 凭据不是有效的 JSON 密钥。',
	'BigQuery credentials_json must be a JSON key': 'BigQuery 凭据必须是 JSON 密钥。',
	'Conversation in progress': '会话正在进行中。',
	'Conversation not found': '未找到会话。',
	'Conversation storage unavailable': '会话存储暂时不可用。',
	"The semantic layer hasn't been created yet, so I can't answer questions. Enable semantic compilation to build it.":
		'语义层尚未创建，暂时无法回答问题。请启用语义编译以创建语义层。',
	'A connection is configured to authenticate as the signed-in user, but the request carried no SSO token.':
		'连接配置为使用当前登录用户的身份认证，但请求未携带 SSO 令牌。',
	"Provide YAML as a multipart 'file' upload or raw request body":
		'请上传 YAML 文件或在请求正文中提供 YAML。',
	'YAML must be UTF-8': 'YAML 文件必须使用 UTF-8 编码。',
	'YAML document must deserialize to a mapping': 'YAML 文档必须解析为映射。',
	'include_ontology applies only to the ossie format': 'include_ontology 仅适用于 Ossie 格式。',
	'This invitation is invalid or has expired.': '此邀请无效或已过期。',
	'Invitation not found.': '未找到邀请。',
	'Invitation not found': '未找到邀请。',
	'User not found.': '未找到用户。',
	'A user with this email already exists.': '已存在使用此邮箱的用户。',
	'Custom prompt not found': '未找到自定义提示词。',
	'Not found': '未找到。',
	'A JSON body is required.': '请求正文必须为 JSON。',
	'Body must be JSON.': '请求正文必须为 JSON。',
	'A password is required.': '请输入密码。',
	'A valid email is required.': '请输入有效的邮箱地址。',
	'A user id is required.': '缺少用户 ID。',
	'Role must be admin or viewer.': '角色必须是管理员或查看者。',
	'A token name is required.': '请输入令牌名称。',
	'expires_in_days must be a number.': '令牌有效期必须是数字。',
	'Missing "issuer" query parameter.': '缺少身份提供方地址参数。',
	'Invalid issuer URL.': '身份提供方地址无效。',
	'Issuer must use https.': '身份提供方地址必须使用 HTTPS。',
	'The last admin cannot be deleted.': '无法删除最后一位管理员。',
	'You cannot change your own role.': '不能更改自己的角色。',
	'The last admin cannot be made a viewer.': '不能将最后一位管理员改为查看者。',
	'Invalid email or password': '邮箱或密码不正确。',
	'Invalid email or password.': '邮箱或密码不正确。',
	'Connection closed before the agent finished.': '助手完成之前连接已断开。',
	'Unknown error': '发生未知错误。',
	'Failed to fetch': '网络连接失败，请检查网络或服务状态。',
	react_sql_agent: '数据查询',
	format_and_respond: '回答整理',
	unconstructable_sql_response: 'SQL 生成',
	start: '启动',
	'Something went wrong. Please try again, and if the issue persists, contact our support':
		'处理时出现问题，请重试。如果问题持续存在，请联系支持人员。',
};

const patterns: Array<[RegExp, (...parts: string[]) => string]> = [
	[
		/^target_db (.+) does not match a catalog database UUID or name\.$/,
		(database) => `目标数据库 ${database} 与目录中的数据库 ID 或名称不匹配。`,
	],
	[/^Term with id (.+) not found$/, (id) => `未找到 ID 为 ${id} 的术语。`],
	[
		/^Connector (.+) not found among loaded connectors$/,
		(connector) => `已加载的连接器中未找到 ${connector}。`,
	],
	[/^Group color must be one of: (.+)$/, (colors) => `用户组颜色必须为以下选项之一：${colors}。`],
	[
		/^The (.+) tag is managed by the system and cannot be (renamed|deleted)$/,
		(name, action) =>
			`标签 ${name} 由系统管理，无法${action === 'renamed' ? '重命名' : '删除'}。`,
	],
	[/^Request failed with status code (\d+)$/, (status) => `请求失败（状态码 ${status}）。`],
	[/^Server responded with (\d+)$/, (status) => `服务器返回状态码 ${status}。`],
	[/^Agent stream failed: (.+)$/, (detail) => `助手处理失败：${localizeError(detail, 'zh-CN')}`],
	[
		/^Agent failed after (.+?): ([\s\S]+)$/,
		(step, detail) =>
			`助手在${localizeError(step, 'zh-CN')}阶段处理失败：${localizeError(detail, 'zh-CN')}`,
	],
	[
		/^(Tag|Zone|Group|Rule|CustomAnalysis|PqlAnalysis|SqlAttribute) (.+) not found$/,
		(kind, id) => {
			const names: Record<string, string> = {
				Tag: '标签',
				Zone: '数据域',
				Group: '用户组',
				Rule: '规则',
				CustomAnalysis: '自定义分析',
				PqlAnalysis: 'PQL 分析',
				SqlAttribute: 'SQL 属性',
			};
			return `未找到${names[kind]} ${id}。`;
		},
	],
	[
		/^(Tag|Group) name must be at most (\d+) characters$/,
		(kind, count) => `${kind === 'Tag' ? '标签' : '用户组'}名称最多为 ${count} 个字符。`,
	],
	[
		/^Rule search term must be at least (\d+) characters$/,
		(count) => `规则搜索词至少需要 ${count} 个字符。`,
	],
	[
		/^Schema (.+) was not found in (.+)\.$/,
		(schema, database) => `数据库 ${database} 中未找到模式 ${schema}。`,
	],
	[
		/^A connection for database (.+) already exists$/,
		(database) => `数据库 ${database} 的连接已存在。`,
	],
	[
		/^The connection's (.+) changed, so the stored (.+) is not reused: enter it again$/,
		() => '服务器设置或用户名已变更，请重新输入连接凭据。',
	],
	[
		/^The ODBC connector needs pyodbc and an ODBC driver manager .+$/,
		() => '请在后端和接入服务安装 pyodbc、ODBC 驱动管理器及目标数据库驱动。',
	],
	[/^No connection found for database (.+)$/, (database) => `未找到数据库 ${database} 的连接。`],
	[
		/^Cannot express this model as Apache Ossie YAML: (.+)$/,
		(detail) => `无法将此模型转换为 Apache Ossie YAML：${localizeError(detail, 'zh-CN')}`,
	],
	[
		/^Cannot read this file as Apache Ossie YAML: (.+)$/,
		(detail) => `无法将此文件作为 Apache Ossie YAML 读取：${localizeError(detail, 'zh-CN')}`,
	],
	[/^Connection is missing required field: (.+)$/, (field) => `连接缺少必填字段：${field}`],
	[
		/^Connection test failed: (.+)$/,
		(detail) => `连接测试失败：${localizeError(detail, 'zh-CN')}`,
	],
	[
		/^Failed to create connection: (.+)$/,
		(detail) => `创建连接失败：${localizeError(detail, 'zh-CN')}`,
	],
	[
		/^Failed to update connection: (.+)$/,
		(detail) => `更新连接失败：${localizeError(detail, 'zh-CN')}`,
	],
	[
		/^Failed to delete connection: (.+)$/,
		(detail) => `删除连接失败：${localizeError(detail, 'zh-CN')}`,
	],
];

export const localizeError = (message: string, locale: Locale): string => {
	if (locale !== 'zh-CN') return message;
	if (Object.prototype.hasOwnProperty.call(messages, message)) return messages[message];
	for (const [pattern, format] of patterns) {
		const match = message.match(pattern);
		if (match) return format(...match.slice(1));
	}
	return message;
};

export const localizeClientError = (message: string): string => {
	if (typeof document === 'undefined') return message;
	const cookie = document.cookie
		.split('; ')
		.find((entry) => entry.startsWith(`${LOCALE_COOKIE}=`));
	return localizeError(message, resolveLocale(cookie?.slice(LOCALE_COOKIE.length + 1)));
};
