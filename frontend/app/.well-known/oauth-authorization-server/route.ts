// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : route.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import { oauthProviderAuthServerMetadata } from '@better-auth/oauth-provider';
import { auth } from '@/auth/auth';

// Publishes SemaNexus's OAuth authorization-server metadata (RFC 8414) so an MCP
// client can discover how to sign a user in.
//
// Better Auth already serves this under /api/auth, but a client only knows the
// issuer — which is SemaNexus's origin — and looks for the document at the origin
// root. Without this route the client finds the page auth gate instead and is
// redirected to /login, so discovery fails before it starts. `/.well-known` is
// exempted from that gate in proxy.ts; the document is public by design and
// contains no secrets.
export const GET = oauthProviderAuthServerMetadata(auth);
