// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : route.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import { withPermission } from '@/auth/with-auth';
import { proxyToBackend } from '@/auth/proxy-backend';

// explorationApi.getDataExplorationGraph — full data-layer graph ({nodes, links}).
export const GET = withPermission({ catalog: ['read'] })((req) => proxyToBackend(req));
