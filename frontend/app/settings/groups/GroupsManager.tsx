// SPDX-License-Identifier: Apache-2.0

'use client';

import { useEffect, useState } from 'react';
import { usersApi } from '@/api/users';
import { useI18n } from '@/i18n';
import type { User } from '@/types/auth';
import { GroupsSection } from './GroupsSection';

export const GroupsManager = () => {
	const { t } = useI18n();
	const [users, setUsers] = useState<User[]>([]);
	const [usersLoading, setUsersLoading] = useState(true);
	const [usersError, setUsersError] = useState(false);

	useEffect(() => {
		void usersApi
			.list()
			.then((listed) => {
				setUsers(listed.users);
				setUsersError(Boolean(listed.error));
				setUsersLoading(false);
			})
			.catch(() => {
				setUsersError(true);
				setUsersLoading(false);
			});
	}, []);

	return (
		<div className="flex h-full flex-col overflow-auto p-10">
			<div className="mx-auto flex w-full max-w-[900px] flex-1 flex-col">
				{usersError ? (
					<p role="alert" className="text-sm text-error">
						{t('Failed to load users.')}
					</p>
				) : (
					<GroupsSection users={users} usersLoading={usersLoading} refreshToken={0} />
				)}
			</div>
		</div>
	);
};
