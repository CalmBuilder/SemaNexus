// SPDX-License-Identifier: Apache-2.0

import { withPermission } from '@/auth/with-auth';
import { proxyToBackend } from '@/auth/proxy-backend';

export const GET = withPermission({ conversationUpload: ['read'] })((req, { user }) =>
	proxyToBackend(req, { userId: user.id }),
);

export const DELETE = withPermission({ conversationUpload: ['manage'] })((req, { user }) =>
	proxyToBackend(req, { userId: user.id }),
);
