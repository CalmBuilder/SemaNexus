// SPDX-License-Identifier: Apache-2.0

import { withPermission } from '@/auth/with-auth';
import { proxyToBackend } from '@/auth/proxy-backend';

// slackApi.available (admin only).
export const GET = withPermission({ slackConnection: ['read'] })((req, { user }) =>
	proxyToBackend(req, { userId: user.id }),
);
