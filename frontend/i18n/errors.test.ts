// @Time    : 2026/12/02 11:57
// @Author  : zhanglp8181
// @File    : errors.test.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import { describe, expect, it } from 'vitest';
import { localizeError } from './errors';

describe('localizeError', () => {
	it('translates known messages and preserves English when selected', () => {
		expect(localizeError('Conversation not found', 'zh-CN')).toBe('未找到会话。');
		expect(localizeError('Conversation not found', 'en')).toBe('Conversation not found');
	});

	it('keeps identifiers and technical details in dynamic errors', () => {
		expect(localizeError("Tag 'abc' not found", 'zh-CN')).toBe("未找到标签 'abc'。");
		expect(localizeError('Connection test failed: timeout', 'zh-CN')).toBe(
			'连接测试失败：timeout',
		);
		expect(localizeError("Schema 'public' was not found in 'warehouse'.", 'zh-CN')).toBe(
			"数据库 'warehouse' 中未找到模式 'public'。",
		);
		expect(
			localizeError('Failed to create connection: Database name is required', 'zh-CN'),
		).toBe('创建连接失败：请输入数据库名称。');
		expect(localizeError('Agent failed after react_sql_agent: timeout', 'zh-CN')).toBe(
			'助手在数据查询阶段处理失败：timeout',
		);
		expect(localizeError("Term with id 'abc' not found", 'zh-CN')).toBe(
			"未找到 ID 为 'abc' 的术语。",
		);
		expect(
			localizeError('The PII tag is managed by the system and cannot be deleted', 'zh-CN'),
		).toBe('标签 PII 由系统管理，无法删除。');
	});

	it('translates fixed errors from the APIs without changing English responses', () => {
		const sso =
			'A connection is configured to authenticate as the signed-in user, but the request carried no SSO bearer token.';
		expect(localizeError(sso, 'zh-CN')).toBe(
			'连接配置为使用当前登录用户的身份认证，但请求未携带 SSO 令牌。',
		);
		expect(localizeError(sso, 'en')).toBe(sso);
		expect(localizeError('Custom prompt not found', 'zh-CN')).toBe('未找到自定义提示词。');
	});

	it('preserves errors without a known translation', () => {
		expect(localizeError('Unexpected backend detail', 'zh-CN')).toBe(
			'Unexpected backend detail',
		);
		expect(localizeError('toString', 'zh-CN')).toBe('toString');
	});
});
