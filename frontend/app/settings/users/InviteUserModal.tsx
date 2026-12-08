// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : InviteUserModal.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

'use client';

import { Dropdown, TextInput } from '@/common/Input';
import { useState } from 'react';
import { ModalCreateNewItem } from '@/common/modal/ModalCreateNewItem';
import { IconName } from '@/common/icons';
import { Role } from '@/enums/auth';
import { useI18n } from '@/i18n';

const ROLE_OPTIONS = [
	{ value: Role.Viewer, label: 'Viewer' },
	{ value: Role.Admin, label: 'Admin' },
];

export type InviteUserInput = {
	email: string;
	name: string;
	role: Role;
};

type InviteUserModalProps = {
	submitting: boolean;
	error: string | null;
	onClose: () => void;
	onInvite: (input: InviteUserInput) => void;
};

export const InviteUserModal = ({ submitting, error, onClose, onInvite }: InviteUserModalProps) => {
	const { t } = useI18n();
	const [email, setEmail] = useState('');
	const [role, setRole] = useState<Role>(Role.Viewer);

	return (
		<ModalCreateNewItem
			open
			onClose={onClose}
			error={error}
			icon={IconName.Envelope}
			title={t('Invite User')}
			submitLabel={submitting ? 'Inviting…' : t('Invite')}
			canSubmit={!submitting && email.trim() !== ''}
			submitting={submitting}
			onSubmit={() => onInvite({ email, name: '', role })}
		>
			<p className="text-sm text-body">
				{t(
					'Create a one-time link for a specific user by email and send it yourself. The link expires in 2 days.',
				)}
			</p>
			<label className="block space-y-1.5" htmlFor="invite-email">
				<span className="text-sm font-semibold text-heading">{t('Email')}</span>
				<TextInput
					id="invite-email"
					type="email"
					required
					autoComplete="off"
					value={email}
					onChange={(event) => setEmail(event.target.value)}
				/>
			</label>
			<label className="block space-y-1.5" htmlFor="invite-role">
				<span className="text-sm font-semibold text-heading">{t('Role')}</span>
				<Dropdown
					id="invite-role"
					value={role}
					options={ROLE_OPTIONS.map((option) => ({ ...option, label: t(option.label) }))}
					onChange={setRole}
				/>
			</label>{' '}
		</ModalCreateNewItem>
	);
};
