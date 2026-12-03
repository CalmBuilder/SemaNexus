// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : page.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import { requireAdmin } from '@/auth/auth-guards';
import { UsersManager } from './UsersManager';

const AdminUsersPage = async () => {
	await requireAdmin();
	return <UsersManager />;
};

export default AdminUsersPage;
