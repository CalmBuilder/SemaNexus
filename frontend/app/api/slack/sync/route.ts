// SPDX-License-Identifier: Apache-2.0

import { withPermission } from '@/auth/with-auth';
import { proxyToBackend } from '@/auth/proxy-backend';

// slackApi.syncNow (admin only).
export const POST = withPermission({ slackConnection: ['manage'] })((req, { user }) =>
	proxyToBackend(req, { userId: user.id }),
);
