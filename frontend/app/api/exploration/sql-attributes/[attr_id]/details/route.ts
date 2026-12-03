// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : route.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import { proxyToBackend } from '@/auth/proxy-backend';
import { withPermission } from '@/auth/with-auth';

// explorationApi.getSqlAttributeExplorationDetails — a SqlAttribute's own Sql query and owning Term, for expanding it on the graph.
export const GET = withPermission({ catalog: ['read'] })((req) => proxyToBackend(req));
