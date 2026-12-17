// SPDX-License-Identifier: Apache-2.0

import { withPermission } from '@/auth/with-auth';
import { proxyToBackend } from '@/auth/proxy-backend';
import { withTagAuthors } from '@/lib/tagAuthors';

// Uploaded conversation memory is shared within its scope; only administrators
// can read or manage uploads. Forward the authenticated identity for auditing.
export const GET = withPermission({ conversationUpload: ['read'] })(async (req, { user }) =>
	withTagAuthors(await proxyToBackend(req, { userId: user.id })),
);

export const POST = withPermission({ conversationUpload: ['manage'] })(async (req, { user }) =>
	withTagAuthors(await proxyToBackend(req, { userId: user.id })),
);
