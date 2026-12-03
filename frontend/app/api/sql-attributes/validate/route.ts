// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : route.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import { withPermission } from '@/auth/with-auth';
import { proxyToBackend } from '@/auth/proxy-backend';

// Validate a SQL expression without writing it. Catalog read is enough.
// Creating an attribute and saving one both require catalog:edit.
export const POST = withPermission({ catalog: ['read'] })((req) => proxyToBackend(req));
