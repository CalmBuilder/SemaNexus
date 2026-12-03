// @Time    : 2026/12/02 11:57
// @Author  : zhanglp8181
// @File    : chat.test.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import { afterEach, describe, expect, it, vi } from 'vitest';
import { streamChat } from './chat';

afterEach(() => vi.unstubAllGlobals());

describe('streamChat language', () => {
	it('sends the selected language without changing the question', async () => {
		const fetchMock = vi.fn().mockResolvedValue(
			new Response('data: [DONE]\n\n', {
				status: 200,
				headers: { 'Content-Type': 'text/event-stream' },
			}),
		);
		vi.stubGlobal('fetch', fetchMock);
		await new Promise<void>((resolve, reject) => {
			streamChat(
				{ question: 'ACTIVE 客户有多少？', locale: 'zh-CN' },
				{
					onStep: () => {},
					onResult: () => {},
					onError: (event) => reject(new Error(event.message)),
					onDone: resolve,
				},
			);
		});

		const payload = JSON.parse(fetchMock.mock.calls[0][1].body as string);
		expect(payload.question).toBe('ACTIVE 客户有多少？');
		expect(payload.locale).toBe('zh-CN');
	});

	it.each([
		['{"error":"Unauthorized"}', 'Unauthorized'],
		['{"detail":"Conversation in progress","error":"Forbidden"}', 'Conversation in progress'],
		['Plain upstream failure', 'Plain upstream failure'],
	])('extracts the message from an error response', async (body, expected) => {
		vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(body, { status: 401 })));
		const message = await new Promise<string>((resolve) => {
			streamChat(
				{ question: 'question' },
				{
					onStep: () => {},
					onResult: () => {},
					onError: (event) => resolve(event.message),
				},
			);
		});
		expect(message).toBe(expected);
	});
});
