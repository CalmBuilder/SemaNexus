// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : internalIdentity.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

export const INTERNAL_USER_HEADER = 'x-semanexus-user-id';

/**
 * Forward the authenticated user identity across the private Next.js →
 * FastAPI hop. FastAPI must not be publicly reachable because this header is
 * trusted without independent verification.
 */
export const buildInternalIdentityHeaders = (userId: string): Record<string, string> => ({
	[INTERNAL_USER_HEADER]: userId,
});
