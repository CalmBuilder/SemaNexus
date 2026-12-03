// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : route.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import { withPermission } from '@/auth/with-auth';
import { proxyToBackend } from '@/auth/proxy-backend';

// termsApi.getSqlAttributes — SqlAttribute nodes for one term.
export const GET = withPermission({ catalog: ['read'] })((req) => proxyToBackend(req));
