// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : route.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import { withPermission } from '@/auth/with-auth';
import { proxyToBackend } from '@/auth/proxy-backend';
import { withOwnerPhotos } from '@/lib/ownerPhotos';

// ownersApi.list — users and groups a picker can offer as an owner.
// Readable by anyone who can open the catalog: a viewer has to see who owns
// a table. The identity goes down so a group's member list is only the
// caller, when they belong to it.
export const GET = withPermission({ catalog: ['read'] })(async (req, { user }) =>
	withOwnerPhotos(await proxyToBackend(req, { userId: user.id })),
);
