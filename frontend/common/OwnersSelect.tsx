// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : OwnersSelect.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

'use client';

import type { OwnerKind } from '@/types/owners';
import { useI18n } from '@/i18n';

export type OwnerOption = {
	id: string;
	name: string;
	kind: OwnerKind;
	color: string | null;
};

const FIELD_CLASS =
	'w-full rounded-lg border border-zinc-300 bg-white px-3 py-2 text-sm text-body outline-none transition-colors focus:border-brand dark:focus:border-brand-light focus:ring-2 focus:ring-brand/30 dark:border-zinc-600 dark:bg-zinc-900 dark:text-zinc-300';

/**
 * One owner, or nobody. Users and groups are separate groups in the list,
 * which is how an id that could be either stays obvious.
 */
export const OwnersSelect = ({
	owners,
	value,
	onChange,
	disabled = false,
}: {
	owners: OwnerOption[];
	/** Empty when the object is unassigned. */
	value: string;
	onChange: (ownerId: string) => void;
	disabled?: boolean;
}) => {
	const { t } = useI18n();
	const users = owners.filter((owner) => owner.kind === 'user');
	const groups = owners.filter((owner) => owner.kind === 'group');
	return (
		<select
			className={FIELD_CLASS}
			value={value}
			disabled={disabled}
			onChange={(event) => onChange(event.target.value)}
			aria-label={t('Owner')}
		>
			<option value="">{t('Unassigned')}</option>
			{users.length > 0 && (
				<optgroup label={t('Users')}>
					{users.map((owner) => (
						<option key={owner.id} value={owner.id}>
							{owner.name}
						</option>
					))}
				</optgroup>
			)}
			{groups.length > 0 && (
				<optgroup label={t('Groups')}>
					{groups.map((owner) => (
						<option key={owner.id} value={owner.id}>
							{owner.name}
						</option>
					))}
				</optgroup>
			)}
		</select>
	);
};
