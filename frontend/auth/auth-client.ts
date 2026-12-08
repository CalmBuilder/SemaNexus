// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : auth-client.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import { createAuthClient } from 'better-auth/react';
import { adminClient, inferAdditionalFields } from 'better-auth/client/plugins';
import type { auth } from '@/auth/auth';
import { ssoClient } from '@better-auth/sso/client';
import { oauthProviderClient } from '@better-auth/oauth-provider/client';
import { ac, roles } from '@/auth/auth-access';

export const authClient = createAuthClient({
	plugins: [
		adminClient({ ac, roles }),
		ssoClient(),
		oauthProviderClient(),
		inferAdditionalFields<typeof auth>(),
	],
});

export const { signIn, signOut, useSession } = authClient;
