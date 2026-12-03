// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : conversations.test.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import { describe, expect, it } from 'vitest';
import { toMessage, type ConversationDetail } from './conversations';

const message: ConversationDetail['messages'][number] = {
	id: 'message-id',
	conversation_id: 'conversation-id',
	role: 'assistant',
	content: 'Agent failed: this may be ordinary text',
	sql_code: null,
	sql_response: null,
	created_at: '2026-12-01T10:00:00Z',
};

describe('conversation message error type', () => {
	it('restores explicit errors and ordinary answers', () => {
		expect(toMessage({ ...message, is_error: true }).isError).toBe(true);
		expect(toMessage({ ...message, is_error: false }).isError).toBe(false);
		expect(toMessage({ ...message, is_error: false }).content).toBe(message.content);
	});

	it('leaves old and unclassified messages unknown', () => {
		expect(toMessage({ ...message, is_error: null }).isError).toBeUndefined();
		expect(toMessage(message).isError).toBeUndefined();
	});
});
