// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : route.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import { proxyToBackend } from '@/auth/proxy-backend';
import { withPermission } from '@/auth/with-auth';

// explorationApi.getTableExplorationDetails — columns-adjacent SQL and Term details for one table.
export const GET = withPermission({ catalog: ['read'] })((req) => proxyToBackend(req));
