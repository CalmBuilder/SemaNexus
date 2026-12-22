// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : route.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import { withPermission } from '@/auth/with-auth';
import { proxyToBackend } from '@/auth/proxy-backend';

// connectionsApi.setSsoFederation — toggle "authenticate as signed-in user"
// on an existing connection (admin only).
export const PATCH = withPermission({ connection: ['manage'] })((req, { user }) =>
	proxyToBackend(req, { userId: user.id }),
);
