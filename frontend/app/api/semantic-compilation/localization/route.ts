// SPDX-License-Identifier: Apache-2.0

import { proxyToBackend } from '@/auth/proxy-backend';
import { withPermission } from '@/auth/with-auth';

export const GET = withPermission({ semanticCompilation: ['manage'] })((request, { user }) =>
	proxyToBackend(request, { userId: user.id }),
);

export const POST = withPermission({ semanticCompilation: ['manage'] })((request, { user }) =>
	proxyToBackend(request, { userId: user.id }),
);
