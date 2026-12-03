// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : auth-guards.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import { headers } from 'next/headers';
import { redirect } from 'next/navigation';
import { auth } from '@/auth/auth';
import { Role } from '@/enums/auth';

/** Authoritative session lookup for server components and route handlers. */
export const getCurrentSession = async () => auth.api.getSession({ headers: await headers() });

/** Require any authenticated user; redirect to /login otherwise. */
export const requireUser = async () => {
	const session = await getCurrentSession();
	if (!session) redirect('/login');
	return session;
};

/**
 * Require an admin. This is the real authorization gate — proxy.ts only does an
 * optimistic cookie-presence check and cannot read the role.
 */
export const requireAdmin = async () => {
	const session = await requireUser();
	if (session.user.role !== Role.Admin) redirect('/chat');
	return session;
};
