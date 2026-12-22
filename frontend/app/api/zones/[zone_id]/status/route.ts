// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : route.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import { withPermission } from '@/auth/with-auth';
import { proxyToBackend } from '@/auth/proxy-backend';

// zonesApi.setEnabled — enable/disable a zone (admin only).
export const PATCH = withPermission({ zone: ['manage'] })((req, { user }) =>
	proxyToBackend(req, { userId: user.id }),
);
