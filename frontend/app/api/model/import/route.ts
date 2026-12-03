// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : route.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import { withPermission } from '@/auth/with-auth';
import { proxyToBackend } from '@/auth/proxy-backend';

// modelInterchangeApi.importModel — upload a native SemaNexus or Apache Ossie model
// YAML file and apply it to the catalog + semantic layer. Admin-only: can
// replace existing data.
export const POST = withPermission({ modelInterchange: ['import'] })((req, { user }) =>
	proxyToBackend(req, { userId: user.id }),
);
