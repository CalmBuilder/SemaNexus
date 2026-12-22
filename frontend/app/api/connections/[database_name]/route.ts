// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : route.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import { withPermission } from '@/auth/with-auth';
import { proxyToBackend } from '@/auth/proxy-backend';

// connectionsApi.update — rewrite a connection's settings (admin only).
export const PUT = withPermission({ connection: ['manage'] })((req, { user }) =>
	proxyToBackend(req, { userId: user.id }),
);

// connectionsApi.delete — remove a connection (admin only).
export const DELETE = withPermission({ connection: ['manage'] })((req, { user }) =>
	proxyToBackend(req, { userId: user.id }),
);
