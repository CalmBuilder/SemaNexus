// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : page.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import { requireAdmin } from '@/auth/auth-guards';
import { AnalyticsView } from '@/components/analyticsPage';

// Analytics is admin-only; non-admins are redirected to /chat.
export default async function AnalyticsPage() {
	await requireAdmin();
	return <AnalyticsView />;
}
