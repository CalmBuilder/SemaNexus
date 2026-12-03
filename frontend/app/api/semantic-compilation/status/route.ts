// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : route.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import { withPermission } from '@/auth/with-auth';
import { proxyToBackend } from '@/auth/proxy-backend';

// Whether the semantic layer has been calculated (any Term exists). The chat
// page uses this to gate the conversation area when the layer is missing.
export const GET = withPermission({ chat: ['use'] })(async (req) => proxyToBackend(req));
