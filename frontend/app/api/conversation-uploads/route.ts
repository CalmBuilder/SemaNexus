// SPDX-License-Identifier: Apache-2.0

import { withPermission } from '@/auth/with-auth';
import { proxyToBackend } from '@/auth/proxy-backend';

// Uploaded conversation memory is shared within its scope; only administrators
// can read or manage uploads. Forward the authenticated identity for auditing.
export const GET = withPermission({ conversationUpload: ['read'] })((req, { user }) =>
	proxyToBackend(req, { userId: user.id }),
);

export const POST = withPermission({ conversationUpload: ['manage'] })((req, { user }) =>
	proxyToBackend(req, { userId: user.id }),
);
