// SPDX-License-Identifier: Apache-2.0

import type { ChatMessage } from '@/types/chat';

/** Phrases an answer uses to say it could not produce what was asked for. */
const COULD_NOT_ANSWER =
	/\b(?:couldn['’]t|could not|can['’]t|cannot|can not|unable to|wasn['’]t able|was not able|not able to|failed to|something went wrong|don['’]t have (?:access|the data|enough))\b/i;

/** True when the wording says the answer could not be produced. */
export const saysCouldNotAnswer = (text: string): boolean =>
	COULD_NOT_ANSWER.test(text) ||
	/(?:我|目前|暂时|暂|抱歉，?)?(?:无法|未能)(?:回答|查询|生成|计算|获取|找到|访问|确定)|没有足够的(?:信息|数据)|出了点问题/.test(
		text,
	);

/**
 * True for an answer that says it could not answer: one that ran no query and drew
 * no chart, and whose wording is an inability ("I couldn't calculate…"). The backend
 * stores these as ordinary replies, so the wording is the only signal; a retry
 * offered on a false match costs the user one click.
 */
export const isUnansweredReply = (message: ChatMessage): boolean => {
	if (message.role !== 'assistant') return false;
	if (message.failed || message.isError) return true;
	if (message.sqlResponse) return false;
	if (/```chart/.test(message.content)) return false;
	return saysCouldNotAnswer(message.content);
};
