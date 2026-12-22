// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : resolve-user.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

// Resolve browser sessions, API tokens and OAuth access tokens in that order.

import { headers } from 'next/headers';
import { getCurrentSession } from '@/auth/auth-guards';
import { extractApiToken, verifyApiToken } from '@/auth/api-token';
import { extractOAuthToken, verifyOAuthToken } from '@/auth/oauth-token';

export type ResolvedUser = { id: string; role: string | null };

export async function resolveUser(): Promise<ResolvedUser | null> {
	const session = await getCurrentSession();
	if (session?.user.id) return { id: session.user.id, role: session.user.role ?? null };

	const requestHeaders = await headers();

	// A SemaNexus token is unambiguous, so presenting one settles which credential is
	// being offered: a revoked or expired token is a 401.
	if (extractApiToken(requestHeaders)) return verifyApiToken(requestHeaders);

	// An opaque OAuth bearer is likewise settled by shape.
	if (extractOAuthToken(requestHeaders)) return verifyOAuthToken(requestHeaders);

	return null;
}

/**
 * Convenience wrapper returning just the resolved user id (or null). See
 * {@link resolveUser}.
 */
export async function resolveUserId(): Promise<string | null> {
	return (await resolveUser())?.id ?? null;
}
