// SPDX-License-Identifier: Apache-2.0

import { withPermission } from '@/auth/with-auth';
import { proxyToBackend } from '@/auth/proxy-backend';
import { withTagAuthors } from '@/lib/tagAuthors';

// One uploaded conversation and its status (admin only). The identity goes
// down because an app chat's memory is visible only to its owner.
export const GET = withPermission({ conversationUpload: ['read'] })(async (req, { user }) =>
	withTagAuthors(await proxyToBackend(req, { userId: user.id })),
);

export const DELETE = withPermission({ conversationUpload: ['manage'] })((req, { user }) =>
	proxyToBackend(req, { userId: user.id }),
);
