// SPDX-License-Identifier: Apache-2.0

import { describe, expect, it } from 'vitest';
import { isUnansweredReply } from './unansweredReply';
import type { ChatMessage } from '../types/chat';

const reply = (content: string, extra: Partial<ChatMessage> = {}): ChatMessage =>
	({ id: '1', role: 'assistant', content, timestamp: 0, ...extra }) as ChatMessage;

describe('isUnansweredReply', () => {
	it('flags replies that say they could not answer', () => {
		expect(
			isUnansweredReply(reply("I couldn't calculate revenue because no tables exist")),
		).toBe(true);
		expect(isUnansweredReply(reply('Something went wrong. Please try again'))).toBe(true);
	});

	it('recognises Chinese failures and preserves successful tabular answers', () => {
		expect(isUnansweredReply(reply('暂时无法查询该门店的订单。'))).toBe(true);
		expect(isUnansweredReply(reply('已完成', { isError: true }))).toBe(true);
		expect(isUnansweredReply(reply('未能找到的订单', { sqlResponse: '[]' }))).toBe(false);
	});
	it('flags failed runs whatever the wording', () => {
		expect(isUnansweredReply(reply('Here you go', { failed: true }))).toBe(true);
	});

	it('does not flag answers that ran a query or drew a chart', () => {
		expect(isUnansweredReply(reply("I couldn't find more", { sqlResponse: 'a,b' }))).toBe(
			false,
		);
		expect(isUnansweredReply(reply("I couldn't…\n```chart\n{}\n```"))).toBe(false);
	});

	it('does not flag a normal answer or a user message', () => {
		expect(isUnansweredReply(reply('Archer Lamble has the most invoices'))).toBe(false);
		expect(isUnansweredReply({ ...reply("I can't"), role: 'user' })).toBe(false);
	});
});
