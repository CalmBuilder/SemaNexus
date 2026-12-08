// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : auth.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import type { authClient } from '@/auth/auth-client';
import { Role } from '@/enums/auth';

/** Session shape inferred from the configured Better Auth client. */
export type AppSession = typeof authClient.$Infer.Session;

/** Authenticated user, including the admin plugin's `role` field. */
type AppUser = AppSession['user'];

export type User = Pick<AppUser, 'id' | 'name' | 'email'> & {
	role: Role;
	/** The photo set on My Profile, when there is one. */
	image?: string | null;
};

export type UpdateUserInput = Pick<User, 'name' | 'role'>;
