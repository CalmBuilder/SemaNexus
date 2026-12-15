// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : UsersManager.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

'use client';

import { SettingsSection } from '@/components/settings/SettingsSection';
import { Text } from '@/common/Text';
import { TextVariant } from '@/enums/text';
import { useEffect, useState } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { useSession } from '@/auth/auth-client';
import { Role } from '@/enums/auth';
import { invitationsApi } from '@/api/invitations';
import { usersApi } from '@/api/users';
import { Button, CopyButton } from '@/common/Button';
import { formatDate } from '@/common/date';
import { Icon, IconName } from '@/common/icons';
import { Size, ButtonTheme } from '@/enums/button';
import { InvitationStatus } from '@/enums/invitation';
import { ToastVariant } from '@/enums/toast';
import { Table, TABLE_CARD_CONTAINER_CLASSNAME } from '@/common/Table';
import { ProductSpinner } from '@/common/Spinner';
import { Toast } from '@/common/Toast';
import { PopoverMenu } from '@/common/PopoverMenu';
import { UserAvatar } from '@/common/UserAvatar';
import { ConfirmModal } from '@/common/modal';
import type { TableColumn } from '@/types/table';
import type { UpdateUserInput, User } from '@/types/auth';
import type { Invitation } from '@/types/invitation';
import { invalidateOwners } from '@/lib/queries/owners';
import { EditUserModal } from './EditUserModal';
import { InviteUserModal, type InviteUserInput } from './InviteUserModal';
import { initials } from '@/lib/initials';
import { useI18n } from '@/i18n';

const invitationStatusLabel: Record<InvitationStatus, string> = {
	[InvitationStatus.Active]: 'Active',
	[InvitationStatus.Expired]: 'Expired',
};

/** The link with the middle of its token elided, so a row stays short; copying still takes the whole link. */
const shortLink = (url: string): string => {
	const at = url.lastIndexOf('/') + 1;
	const token = url.slice(at);
	return token.length > 12 ? `${url.slice(0, at)}${token.slice(0, 6)}…${token.slice(-4)}` : url;
};

const actionErrorMessage = (error: unknown, fallback: string): string => {
	if (typeof error === 'object' && error && 'message' in error) {
		const message = (error as { message?: string }).message;
		if (message) return message;
	}
	return fallback;
};

export const UsersManager = () => {
	const { t } = useI18n();
	const queryClient = useQueryClient();
	const { data: session } = useSession();
	const [users, setUsers] = useState<User[]>([]);
	const [loading, setLoading] = useState(true);
	const [error, setError] = useState<string | null>(null);
	const [busyId, setBusyId] = useState<string | null>(null);
	const [inviteOpen, setInviteOpen] = useState(false);
	const [inviting, setInviting] = useState(false);
	const [inviteError, setInviteError] = useState<string | null>(null);
	const [editingUser, setEditingUser] = useState<User | null>(null);
	const [editing, setEditing] = useState(false);
	const [editError, setEditError] = useState<string | null>(null);
	const [pendingDeleteUser, setPendingDeleteUser] = useState<User | null>(null);
	const [invitations, setInvitations] = useState<Invitation[]>([]);

	const currentUserId = session?.user.id;
	const adminCount = users.filter((user) => user.role === Role.Admin).length;
	const editingRoleLockedReason =
		editingUser?.id === currentUserId
			? 'You cannot change your own role.'
			: editingUser?.role === Role.Admin && adminCount <= 1
				? 'The last admin cannot be made a viewer.'
				: null;

	useEffect(() => {
		void Promise.all([usersApi.list(), invitationsApi.list()]).then(([listed, invited]) => {
			setUsers(listed.users);
			setError(listed.error ?? (invited.error ? (invited.message ?? null) : null));
			if (!invited.error) setInvitations(invited.invitations);
			setLoading(false);
		});
	}, []);

	const runAction = async (id: string, action: () => Promise<{ error?: unknown }>) => {
		setBusyId(id);
		setError(null);
		const actionResult = await action();
		if (actionResult.error) {
			setError(actionErrorMessage(actionResult.error, t('Action failed.')));
		} else {
			await invalidateOwners(queryClient);
		}
		const listed = await usersApi.list();
		setUsers(listed.users);
		if (listed.error) setError(listed.error);
		setBusyId(null);
	};

	const inviteUser = async ({ email, name, role }: InviteUserInput) => {
		setInviting(true);
		setInviteError(null);
		const result = await invitationsApi.create({ email, name, role });
		if (result.error) {
			setInviteError(result.message ?? t('Failed to invite the user.'));
			setInviting(false);
			return;
		}
		setInviteOpen(false);
		setInviting(false);
		const [listed, invited] = await Promise.all([usersApi.list(), invitationsApi.list()]);
		setUsers(listed.users);
		if (listed.error) setError(listed.error);
		if (invited.error) setError(invited.message ?? t('Failed to load invitations.'));
		else setInvitations(invited.invitations);
	};

	const editUser = async (user: User, input: UpdateUserInput) => {
		if (user.id === currentUserId && input.role !== user.role) {
			setEditError(t('You cannot change your own role.'));
			return;
		}
		if (user.role === Role.Admin && adminCount <= 1 && input.role !== Role.Admin) {
			setEditError(t('The last admin cannot be made a viewer.'));
			return;
		}
		setEditing(true);
		setEditError(null);
		const result = await usersApi.update(user.id, input);
		if (result.error) {
			setEditError(actionErrorMessage(result.error, t('Failed to update the user.')));
			setEditing(false);
			return;
		}
		await invalidateOwners(queryClient);
		const listed = await usersApi.list();
		if (listed.error) {
			setError(listed.error);
		} else {
			setUsers(listed.users);
		}
		setEditingUser(null);
		setEditing(false);
	};

	const deleteUser = (user: User) => {
		setPendingDeleteUser(user);
	};

	const confirmDeleteUser = async () => {
		if (!pendingDeleteUser) return;
		await runAction(pendingDeleteUser.id, () => usersApi.remove(pendingDeleteUser.id));
		setPendingDeleteUser(null);
	};

	const resetPassword = (user: User) => {
		void (async () => {
			setBusyId(user.id);
			setError(null);
			const result = await invitationsApi.resetPassword(user.id);
			if (result.error) {
				setError(result.message ?? t('Failed to reset the password.'));
				setBusyId(null);
				return;
			}
			const [listed, invited] = await Promise.all([usersApi.list(), invitationsApi.list()]);
			setUsers(listed.users);
			if (listed.error) setError(listed.error);
			if (invited.error) setError(invited.message ?? t('Failed to load invitations.'));
			else setInvitations(invited.invitations);
			setBusyId(null);
		})();
	};

	const deleteInvitation = (invitation: Invitation) => {
		void (async () => {
			setBusyId(invitation.id);
			setError(null);
			const result = await invitationsApi.remove(invitation.id);
			if (result.error) {
				setError(result.message ?? t('Failed to delete the invitation.'));
				setBusyId(null);
				return;
			}
			setInvitations((rows) => rows.filter((row) => row.id !== invitation.id));
			setBusyId(null);
		})();
	};

	const columns: TableColumn<User>[] = [
		{
			key: 'name',
			header: t('User Name'),
			cell: (user) => (
				<span className="flex min-w-0 items-center gap-2">
					<UserAvatar size="sm" image={user.image}>
						{initials(user.name || user.email || '')}
					</UserAvatar>
					<span className="min-w-0 truncate">{user.name || '—'}</span>
				</span>
			),
		},
		{
			key: 'email',
			header: t('Email'),
			cell: (user) => user.email,
		},
		{
			key: 'role',
			header: t('Role'),
			width: 'w-32',
			nowrap: true,
			cell: (user) => t(user.role === Role.Admin ? 'Admin' : 'Viewer'),
		},
		{
			key: 'actions',
			header: <span className="sr-only">{t('Actions')}</span>,
			width: 'w-px',
			nowrap: true,
			// Hugs its button: tighter side padding than the other columns.
			headerClassName: 'px-2! text-right',
			className: 'px-2!',
			cell: (user) => {
				const isAdmin = user.role === Role.Admin;
				// Never let the last admin be demoted or deleted.
				const isLastAdmin = isAdmin && adminCount <= 1;
				const isSelf = currentUserId != null && user.id === currentUserId;
				const busy = busyId === user.id;
				return (
					<div className="flex justify-end">
						<PopoverMenu
							items={[
								{
									label: t('Edit'),
									icon: <Icon name={IconName.Pencil} className="h-6 w-6" />,
									onClick: () => {
										setEditError(null);
										setEditingUser(user);
									},
								},
								{
									label: t('Reset Password'),
									icon: <Icon name={IconName.Key} className="h-6 w-6" />,
									onClick: () => resetPassword(user),
									disabled: isSelf,
								},
								{
									label: t('Delete'),
									icon: <Icon name={IconName.Trash} className="h-6 w-6" />,
									onClick: () => void deleteUser(user),
									disabled: isLastAdmin,
									danger: true,
								},
							]}
							trigger={({ toggle }) => (
								<Button
									theme={ButtonTheme.Icon}
									size={Size.SMALL}
									iconOnly
									type="button"
									disabled={busy}
									onClick={toggle}
									aria-label={`Actions for ${user.name || user.email}`}
								>
									<Icon name={IconName.DotsVertical} className="h-6 w-6" />
								</Button>
							)}
						/>
					</div>
				);
			},
		},
	];

	const invitationColumns: TableColumn<Invitation>[] = [
		{
			key: 'email',
			header: t('Email'),
			cell: (invitation) => invitation.email,
		},
		{
			key: 'role',
			header: t('Role'),
			width: 'w-28',
			nowrap: true,
			cell: (invitation) => t(invitation.role === Role.Admin ? 'Admin' : 'Viewer'),
		},
		{
			key: 'status',
			header: t('Status'),
			width: 'w-28',
			nowrap: true,
			cell: (invitation) =>
				invitation.status === InvitationStatus.Expired ? (
					<span className="inline-flex items-center gap-1 text-secondary">
						<Icon name={IconName.Info} className="h-4 w-4 shrink-0" aria-hidden />
						{t(invitationStatusLabel[invitation.status])}
					</span>
				) : (
					t(invitationStatusLabel[invitation.status])
				),
		},
		{
			key: 'expires',
			header: t('Expires'),
			width: 'w-40',
			nowrap: true,
			cell: (invitation) => formatDate(invitation.expires_at, 'MMM DD YYYY HH:mm'),
		},
		{
			key: 'link',
			header: t('Link'),
			truncate: true,
			maxWidthClass: 'max-w-md',
			title: (invitation) => invitation.url ?? '',
			cell: (invitation) =>
				invitation.url ? (
					<div className="group flex min-w-0 items-center justify-between gap-1">
						<code
							className="min-w-0 flex-1 truncate font-mono text-xs"
							title={invitation.url}
						>
							{shortLink(invitation.url)}
						</code>
						<CopyButton text={invitation.url} className="shrink-0 opacity-100" />
					</div>
				) : (
					<span className="text-secondary">—</span>
				),
		},
		{
			key: 'actions',
			header: <span className="sr-only">{t('Actions')}</span>,
			width: 'w-px',
			nowrap: true,
			// Hugs its button: tighter side padding than the other columns.
			headerClassName: 'px-2! text-right',
			className: 'px-2!',
			cell: (invitation) => (
				<div className="flex justify-end">
					<PopoverMenu
						items={[
							{
								label: t('Delete Invite'),
								icon: <Icon name={IconName.Trash} className="h-6 w-6" />,
								onClick: () => deleteInvitation(invitation),
								danger: true,
								disabled: busyId === invitation.id,
							},
						]}
						trigger={({ toggle }) => (
							<Button
								theme={ButtonTheme.Icon}
								size={Size.SMALL}
								iconOnly
								type="button"
								onClick={toggle}
								aria-label={`Actions for ${invitation.email}`}
							>
								<Icon name={IconName.DotsVertical} className="h-6 w-6" />
							</Button>
						)}
					/>
				</div>
			),
		},
	];

	// Nothing of the page is shown until both lists are known, so the header and
	// empty tables do not flash before the data replaces them.
	if (loading) {
		return (
			<div className="flex h-full flex-col overflow-auto p-10">
				<div className="mx-auto flex w-full max-w-[1200px] flex-1 items-center justify-center">
					<ProductSpinner aria-label={t('Loading users')} />
				</div>
			</div>
		);
	}

	return (
		<div className="h-full overflow-auto p-10">
			<div className="mx-auto max-w-[1200px]">
				<div className="mb-5">
					<div className="flex items-center gap-2">
						<Icon name={IconName.Users} className="h-6 w-6 shrink-0 text-body" />
						<Text as="h1" variant={TextVariant.PageTitle}>
							{t('Users')}
						</Text>
					</div>
				</div>

				<div className="flex flex-col gap-5">
					<SettingsSection
						title={t('Users')}
						hint={t(
							'Admins manage users; viewers can read the other pages and use chat.',
						)}
					>
						<Table
							containerClassName={TABLE_CARD_CONTAINER_CLASSNAME}
							columns={columns}
							rows={users}
							rowKey={(user) => user.id}
							layout="auto"
							emptyMessage={t('No Users Found')}
							emptyIcon={IconName.User}
						/>
					</SettingsSection>

					<SettingsSection
						title={t('Invitations')}
						hint={t(
							'Create a one-time link for a specific user by email and send it yourself. The link expires in 2 days.',
						)}
						action={
							<Button
								theme={ButtonTheme.Primary}
								size={Size.REGULAR}
								iconPosition="left"
								type="button"
								onClick={() => {
									setInviteError(null);
									setInviteOpen(true);
								}}
							>
								<Icon name={IconName.Envelope} className="h-6 w-6" />
								{t('Invite')}
							</Button>
						}
					>
						<Table
							containerClassName={TABLE_CARD_CONTAINER_CLASSNAME}
							columns={invitationColumns}
							rows={invitations}
							rowKey={(invitation) => invitation.id}
							layout="auto"
							emptyMessage={t('No Invitations')}
							emptyIcon={IconName.Envelope}
						/>
					</SettingsSection>
				</div>
			</div>

			{inviteOpen ? (
				<InviteUserModal
					submitting={inviting}
					error={inviteError}
					onClose={() => setInviteOpen(false)}
					onInvite={(input) => {
						void inviteUser(input);
					}}
				/>
			) : null}

			{editingUser ? (
				<EditUserModal
					user={editingUser}
					roleLockedReason={editingRoleLockedReason}
					submitting={editing}
					error={editError}
					onClose={() => {
						if (!editing) setEditingUser(null);
					}}
					onEdit={(input) => {
						void editUser(editingUser, input);
					}}
				/>
			) : null}

			<ConfirmModal
				open={pendingDeleteUser !== null}
				title={t('Delete User')}
				message={
					pendingDeleteUser == null
						? ''
						: `Delete user "${pendingDeleteUser.name || pendingDeleteUser.email}"? This permanently removes the account and its data.`
				}
				confirmLabel={t('Delete')}
				onConfirm={confirmDeleteUser}
				onCancel={() => {
					if (pendingDeleteUser == null || busyId !== pendingDeleteUser.id) {
						setPendingDeleteUser(null);
					}
				}}
				confirming={pendingDeleteUser != null && busyId === pendingDeleteUser.id}
			/>

			<Toast
				open={error !== null}
				message={error ?? ''}
				variant={ToastVariant.Error}
				onClose={() => setError(null)}
			/>
		</div>
	);
};
