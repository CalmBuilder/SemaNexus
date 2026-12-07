// SPDX-License-Identifier: Apache-2.0

import { requireAdmin } from '@/auth/auth-guards';
import { GroupsManager } from './GroupsManager';

const AdminGroupsPage = async () => {
	await requireAdmin();
	return <GroupsManager />;
};

export default AdminGroupsPage;
