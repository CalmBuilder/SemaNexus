// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : analytics.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import type { User } from '@/types/auth';

export type ConversationAnalytics = {
	id: string;
	user: User;
	source: string;
	question: string;
	question_timestamp: string;
	response: string | null;
	response_timestamp: string | null;
	sql: string | null;
};
