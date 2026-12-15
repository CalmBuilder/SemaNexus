// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : apiSelects.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

/**
 * The fields each Prisma-backed route publishes.
 *
 * Without an explicit `select` the API is "whatever the model happens to
 * have" — add a column and it ships, undeclared and unreviewed. Naming every
 * field here keeps the exposed surface a deliberate choice, and Prisma narrows
 * the returned type to match, so the zod declarations in the neighbouring
 * `openapi.ts` modules describe what actually goes out.
 *
 * Each list mirrors a schema in `lib/openapiSchemas.ts`; change one and change
 * the other.
 */

export const conversationSelect = {
	id: true,
	user_id: true,
	title: true,
	created_at: true,
	updated_at: true,
} as const;

export const messageSelect = {
	id: true,
	conversation_id: true,
	role: true,
	content: true,
	sql_code: true,
	sql_response: true,
	target_db: true,
	flag: { select: { is_error: true } },
	created_at: true,
} as const;

/** Keep message metadata flat in the API; missing flags mean unknown. */
export const serializeMessage = <T extends { flag: { is_error: boolean } | null }>(row: T) => {
	const { flag, ...message } = row;
	return { ...message, is_error: flag?.is_error ?? null };
};

export const acronymSelect = {
	id: true,
	name: true,
	description: true,
	created_at: true,
	updated_at: true,
} as const;

/** The analytics report joins the User to resolve a display name. */
export const analyticsSelect = {
	id: true,
	user_id: true,
	source: true,
	question: true,
	question_timestamp: true,
	response: true,
	response_timestamp: true,
	sql: true,
	target_db: true,
	user: {
		select: { id: true, name: true, email: true, role: true, image: true, updatedAt: true },
	},
} as const;
