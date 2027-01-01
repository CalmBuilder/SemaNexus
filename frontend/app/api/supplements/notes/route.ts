// SPDX-License-Identifier: Apache-2.0

import { withPermission } from '@/auth/with-auth';
import { proxyToBackend } from '@/auth/proxy-backend';

// The Supplements' notes on one catalog table or column, for its page.
export const GET = withPermission({ acronym: ['read'] })(async (req) => proxyToBackend(req));
