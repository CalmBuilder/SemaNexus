// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : page.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

'use client';

import { useI18n } from '@/i18n';

import { useCallback, useEffect, useMemo, useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Icon, IconName } from '@/common/icons';
import { SkeletonBlock, SkeletonTable } from '@/common/Skeleton';
import { TABLE_THEAD_CLASSNAME } from '@/common/Table';
import { Button } from '@/common/Button';
import { EmptyState } from '@/common/EmptyState';
import { Size, ButtonTheme } from '@/enums/button';
import { EmptyStateVariant } from '@/enums/emptyState';
import { ModalCreateNewItem, ConfirmModal } from '@/common/modal';
import { PopoverMenu } from '@/common/PopoverMenu';
import { acronymsApi, promptsApi, supplementsApi, type Acronym, type Prompt } from '@/api/settings';
import { SupplementLinks } from '@/components/settings/SupplementLinks';
import { promptsAfterFailedCreate } from '@/lib/customPrompts';
import { enrichmentLinks } from '@/lib/supplements';
import { SkeletonVariant } from '@/enums/skeleton';
import type { SupplementEnrichment } from '@/types/supplements';

const ENRICHMENTS_QUERY_KEY = ['supplements', 'enrichments'];

type SettingsSectionProps = {
	title: string;
	subtitle: string;
	prompts: Prompt[];
	loading: boolean;
	onCreate: (content: string) => Promise<void>;
	onUpdate: (id: string, content: string) => Promise<void>;
	onDelete: (id: string) => Promise<void>;
};

const AcronymRow = ({
	acronym,
	enrichment,
	onEdit,
	onDelete,
}: {
	acronym: Acronym;
	enrichment: SupplementEnrichment | null | undefined;
	onEdit: (a: Acronym) => void;
	onDelete: (a: Acronym) => void;
}) => {
	const { t } = useI18n();
	return (
		<tr className="border-b border-zinc-100 transition-colors last:border-b-0 hover:bg-zinc-50/80 dark:border-zinc-800 dark:hover:bg-zinc-900/50">
			<td className="px-3 py-2 font-medium text-heading dark:text-zinc-200">
				{acronym.name}
			</td>
			<td className="px-3 py-2 wrap-anywhere text-heading dark:text-zinc-200">
				{acronym.description}
			</td>
			<td className="px-3 py-2 whitespace-nowrap">
				<SupplementLinks
					name={acronym.name}
					groups={enrichmentLinks(enrichment ?? undefined)}
					digested={enrichment === null ? undefined : enrichment !== undefined}
				/>
			</td>
			<td className="relative px-2 py-2 text-right">
				<PopoverMenu
					items={[
						{
							label: t('Edit'),
							icon: <Icon name={IconName.Pencil} className="h-3.5 w-3.5" />,
							onClick: () => onEdit(acronym),
						},
						{
							label: t('Delete'),
							icon: <Icon name={IconName.Trash} className="h-3.5 w-3.5" />,
							onClick: () => onDelete(acronym),
							danger: true,
						},
					]}
					trigger={({ toggle }) => (
						<Button
							theme={ButtonTheme.IconNeutral}
							size={Size.SMALL}
							iconOnly
							type="button"
							onClick={toggle}
						>
							<Icon name={IconName.DotsVertical} className="h-4 w-4" />
						</Button>
					)}
				/>
			</td>
		</tr>
	);
};

const AcronymsSection = () => {
	const { t } = useI18n();
	const [acronyms, setAcronyms] = useState<Acronym[]>([]);
	const [loading, setLoading] = useState(true);
	const [modalOpen, setModalOpen] = useState(false);
	const [editingAcronym, setEditingAcronym] = useState<Acronym | null>(null);
	const [confirmDelete, setConfirmDelete] = useState<Acronym | null>(null);
	const [name, setName] = useState('');
	const [description, setDescription] = useState('');
	// The last answer from the name check, keyed by the name it was asked about.
	const [nameCheck, setNameCheck] = useState<{ name: string; exists: boolean } | null>(null);

	// Written by the semantic compile, not by this page, so read once. A
	// failed read leaves every row without links rather than failing the list.
	const queryClient = useQueryClient();
	const { data: enrichments } = useQuery({
		queryKey: ENRICHMENTS_QUERY_KEY,
		queryFn: async () => {
			const res = await supplementsApi.getEnrichments();
			if (res.error) throw new Error(res.message);
			return res;
		},
	});
	const enrichmentsById = useMemo(
		() =>
			enrichments == null ? null : new Map(enrichments.data.map((e) => [e.supplement_id, e])),
		[enrichments],
	);

	const isEditing = editingAcronym !== null;

	// A name is only checked when there is one and it is not the acronym's own.
	const trimmedName = name.trim();
	const needsNameCheck =
		trimmedName !== '' && !(isEditing && trimmedName === editingAcronym.name);
	// Checking is whatever has no answer yet for the name now typed, so it
	// needs no state of its own and cannot be left stuck on by a stale reply.
	const nameCheckSettled = nameCheck?.name === trimmedName;
	const nameExists = needsNameCheck && nameCheckSettled && nameCheck.exists;
	const checkingName = needsNameCheck && !nameCheckSettled;

	const fetchAcronyms = useCallback(async () => {
		setLoading(true);
		try {
			const data = await acronymsApi.get();
			setAcronyms(data);
		} catch {
			setAcronyms([]);
		} finally {
			setLoading(false);
		}
	}, []);

	// First load. `loading` already starts true, so nothing is set up front.
	useEffect(() => {
		let cancelled = false;
		acronymsApi
			.get()
			.then((data) => {
				if (!cancelled) setAcronyms(data);
			})
			.catch(() => {
				if (!cancelled) setAcronyms([]);
			})
			.finally(() => {
				if (!cancelled) setLoading(false);
			});
		return () => {
			cancelled = true;
		};
	}, []);

	useEffect(() => {
		if (!needsNameCheck) return;

		const timer = setTimeout(async () => {
			let exists = false;
			try {
				({ exists } = await acronymsApi.checkName(trimmedName));
			} catch {
				exists = false;
			}
			setNameCheck({ name: trimmedName, exists });
		}, 1000);

		return () => clearTimeout(timer);
	}, [trimmedName, needsNameCheck]);

	const openAddModal = () => {
		setEditingAcronym(null);
		setName('');
		setDescription('');
		setModalOpen(true);
	};

	const openEditModal = (a: Acronym) => {
		setEditingAcronym(a);
		setName(a.name);
		setDescription(a.description);
		setModalOpen(true);
	};

	const handleClose = () => {
		setModalOpen(false);
		setEditingAcronym(null);
		setName('');
		setDescription('');
		setNameCheck(null);
	};

	const canSubmit = name.trim() && description.trim() && !nameExists && !checkingName;

	const handleSubmit = async () => {
		if (!canSubmit) return;
		if (isEditing) {
			await acronymsApi.update(editingAcronym.id, {
				name: name.trim(),
				description: description.trim(),
			});
		} else {
			await acronymsApi.create({ name: name.trim(), description: description.trim() });
		}
		handleClose();
		await fetchAcronyms();
		// An edited text's digests were emptied, so its old links are gone.
		await queryClient.invalidateQueries({ queryKey: ENRICHMENTS_QUERY_KEY });
	};

	const handleDelete = async () => {
		if (!confirmDelete) return;
		await acronymsApi.delete(confirmDelete.id);
		setConfirmDelete(null);
		await fetchAcronyms();
	};

	const hasAcronyms = acronyms.length > 0;

	return (
		<div className="rounded-lg border border-zinc-200/90 bg-surface-default/90 p-5 shadow-sm ring-1 ring-zinc-950/[0.04] dark:border-zinc-700/90 dark:bg-zinc-950/50 dark:ring-surface-default/[0.06]">
			<div className="flex items-center justify-between">
				<div className="flex items-baseline gap-2">
					<h2 className="text-sm font-semibold text-heading dark:text-zinc-100">
						{t('Supplements')}
					</h2>
					<span className="text-sm text-secondary dark:text-zinc-400">
						{t('Define definitions for your account, department, or database context')}
					</span>
				</div>
				{hasAcronyms && (
					<Button
						theme={ButtonTheme.Soft}
						size={Size.REGULAR}
						type="button"
						onClick={openAddModal}
						iconPosition="left"
					>
						<Icon name={IconName.ChatBubble} className="h-3.5 w-3.5" />
						{t('Add')}
					</Button>
				)}
			</div>

			{loading ? (
				<div className="mt-4" role="status" aria-label={t('Loading supplements')}>
					<SkeletonTable columns={4} rows={5} />
				</div>
			) : hasAcronyms ? (
				<div className="mt-4 overflow-visible rounded-md border border-zinc-200/90 dark:border-zinc-700">
					<table className="w-full min-w-[28rem] text-left text-sm">
						<thead>
							<tr className={TABLE_THEAD_CLASSNAME}>
								<th className="px-3 py-2">{t('Name')}</th>
								<th className="px-3 py-2">{t('Description')}</th>
								<th className="px-3 py-2 whitespace-nowrap">{t('Enriched')}</th>
								<th className="w-10" />
							</tr>
						</thead>
						<tbody>
							{acronyms.map((a) => (
								<AcronymRow
									key={a.id}
									acronym={a}
									enrichment={
										enrichmentsById === null ? null : enrichmentsById.get(a.id)
									}
									onEdit={openEditModal}
									onDelete={setConfirmDelete}
								/>
							))}
						</tbody>
					</table>
				</div>
			) : (
				<EmptyState
					variant={EmptyStateVariant.Inline}
					title={t('No Supplements Created Yet')}
					action={{
						label: t('Add Supplement'),
						icon: IconName.ChatBubble,
						onClick: openAddModal,
					}}
					className="mt-4 rounded-lg border border-dashed border-zinc-200 bg-surface-default/70 dark:border-zinc-700 dark:bg-zinc-900/30"
				/>
			)}

			<ModalCreateNewItem
				open={modalOpen}
				onClose={handleClose}
				title={isEditing ? t('Edit Supplement') : t('Add Supplement')}
				submitLabel={isEditing ? t('Save') : t('Add')}
				onSubmit={handleSubmit}
				canSubmit={Boolean(canSubmit)}
			>
				<div>
					<label className="mb-1.5 block text-sm font-medium text-heading dark:text-zinc-100">
						{t('Name')}
					</label>
					<input
						type="text"
						value={name}
						onChange={(e) => setName(e.target.value)}
						placeholder={t('Name')}
						className={`w-full rounded-lg border bg-white px-3 py-2 text-sm text-body outline-none transition-colors placeholder:text-secondary dark:bg-zinc-900 dark:text-zinc-300 dark:placeholder:text-zinc-500 ${nameExists ? 'border-red-400 focus:border-red-500 focus:ring-2 focus:ring-red-500/30 dark:border-red-500 dark:focus:border-red-400 dark:focus:ring-red-400/30' : 'border-zinc-300 focus:border-brand dark:focus:border-brand-light focus:ring-2 focus:ring-brand/30 dark:border-zinc-600 dark:focus:border-brand-light dark:focus:ring-brand-light/30'}`}
					/>
					{nameExists && (
						<p className="mt-1 text-xs text-red-500 dark:text-red-400">
							{t('An acronym with this name already exists')}
						</p>
					)}
					{checkingName && name.trim() && (
						<p className="mt-1 text-xs text-secondary dark:text-zinc-500">
							{t('Checking name…')}
						</p>
					)}
				</div>
				<div>
					<label className="mb-1.5 block text-sm font-medium text-heading dark:text-zinc-100">
						{t('Description')}
					</label>
					<textarea
						value={description}
						onChange={(e) => setDescription(e.target.value)}
						placeholder={t('Add Short Description')}
						rows={4}
						className="w-full resize-y rounded-lg border border-zinc-300 bg-white px-3 py-2 text-sm text-body outline-none transition-colors placeholder:text-secondary focus:border-brand dark:focus:border-brand-light focus:ring-2 focus:ring-brand/30 dark:border-zinc-600 dark:bg-zinc-900 dark:text-zinc-300 dark:placeholder:text-zinc-500 dark:focus:border-brand-light dark:focus:ring-brand-light/30"
					/>
				</div>
			</ModalCreateNewItem>

			<ConfirmModal
				open={confirmDelete !== null}
				title={t('Delete Acronym')}
				message={t(
					'Are you sure you want to delete this acronym? This action cannot be undone.',
				)}
				onConfirm={handleDelete}
				onCancel={() => setConfirmDelete(null)}
			/>
		</div>
	);
};

const SettingsSection = ({
	title,
	subtitle,
	prompts,
	loading,
	onCreate,
	onUpdate,
	onDelete,
}: SettingsSectionProps) => {
	const { t } = useI18n();
	const hasPrompts = prompts.length > 0;
	const [editing, setEditing] = useState(false);

	const [draft, setDraft] = useState('');
	const [saving, setSaving] = useState(false);
	const [saveError, setSaveError] = useState<string | null>(null);

	const handleButtonClick = () => {
		setDraft(prompts[0]?.content ?? '');
		setSaveError(null);
		setEditing(true);
	};

	const handleSave = async () => {
		const trimmed = draft.trim();
		if (saving || (!hasPrompts && !trimmed)) return;
		setSaving(true);
		setSaveError(null);
		try {
			if (!hasPrompts) await onCreate(trimmed);
			else if (trimmed) await onUpdate(prompts[0].id, trimmed);
			else await onDelete(prompts[0].id);
			setEditing(false);
		} catch {
			setSaveError(
				!hasPrompts
					? t('Failed to create custom prompt.')
					: trimmed
						? t('Failed to save custom prompt.')
						: t('Failed to delete custom prompt.'),
			);
		} finally {
			setSaving(false);
		}
	};

	return (
		<div className="rounded-lg border border-zinc-200/90 bg-surface-default/90 shadow-sm ring-1 ring-zinc-950/[0.04] dark:border-zinc-700/90 dark:bg-zinc-950/50 dark:ring-surface-default/[0.06]">
			<div className="flex items-center justify-between border-b border-zinc-200/90 px-5 py-3.5 dark:border-zinc-700/90">
				<div className="flex items-center gap-2">
					<h2 className="text-sm font-semibold text-heading">{title}</h2>
					<span className="text-sm text-secondary">{subtitle}</span>
				</div>
				{editing ? (
					<div className="flex shrink-0 gap-2">
						<Button
							theme={ButtonTheme.Outline}
							type="button"
							disabled={saving}
							onClick={() => setEditing(false)}
						>
							{t('Discard')}
						</Button>
						<Button
							theme={ButtonTheme.Primary}
							type="button"
							disabled={saving || (!hasPrompts && !draft.trim())}
							onClick={() => void handleSave()}
						>
							{saving ? t('Saving…') : t('Save')}
						</Button>
					</div>
				) : (
					<Button
						theme={ButtonTheme.Outline}
						size={Size.SMALL}
						type="button"
						disabled={loading}
						onClick={handleButtonClick}
						iconPosition="left"
					>
						<Icon name={IconName.Pencil} className="h-3.5 w-3.5" />
						{hasPrompts ? t('Edit') : t('Add')}
					</Button>
				)}
			</div>

			{editing ? (
				<div className="settings-edit-field space-y-2 p-4">
					<textarea
						autoFocus
						aria-label={t('Prompt')}
						placeholder={t('Enter Your Custom Prompt Prefix…')}
						className="w-full rounded-lg p-3 text-sm text-body"
						readOnly={saving}
						rows={Math.max(4, draft.split('\n').length)}
						value={draft}
						onChange={(e) => {
							setDraft(e.target.value);
							setSaveError(null);
						}}
					/>
					{saveError ? (
						<p role="alert" className="text-sm text-red-600">
							{saveError}
						</p>
					) : null}
				</div>
			) : hasPrompts ? (
				<div className="space-y-3 p-4">
					<div className="rounded-lg border border-zinc-200/90 bg-white p-4 dark:border-zinc-700/90 dark:bg-zinc-900/60">
						<span className="mb-2 block text-xs font-semibold uppercase tracking-wide text-secondary">
							{t('Prompt')}
						</span>
						<p className="whitespace-pre-wrap wrap-anywhere text-sm text-body">
							{prompts[0].content}
						</p>
					</div>
				</div>
			) : loading ? (
				<div
					className="space-y-3 rounded-b-lg bg-zinc-50/80 p-4 dark:bg-zinc-900/30"
					role="status"
					aria-label={t('Loading custom prompts')}
				>
					<SkeletonBlock className="h-3 w-20" />
					<SkeletonBlock variant={SkeletonVariant.RECTANGLE} className="h-24 w-full" />
				</div>
			) : (
				<EmptyState
					variant={EmptyStateVariant.Inline}
					icon={IconName.ChatBubble}
					title={t('No Prompt')}
					className="rounded-b-lg bg-zinc-50/80 dark:bg-zinc-900/30"
				/>
			)}
		</div>
	);
};

export default function SemanticInputSettingsPage() {
	const { t } = useI18n();
	const [prompts, setPrompts] = useState<Prompt[]>([]);
	const [loading, setLoading] = useState(true);
	const [error, setError] = useState<string | null>(null);

	// First load. `loading` starts true and `error` starts null, so nothing is
	// set up front.
	useEffect(() => {
		let cancelled = false;
		promptsApi
			.get()
			.then((data) => {
				if (!cancelled) setPrompts(data);
			})
			.catch(() => {
				if (!cancelled) setError('Failed to load custom prompts.');
			})
			.finally(() => {
				if (!cancelled) setLoading(false);
			});
		return () => {
			cancelled = true;
		};
	}, []);

	const handleCreate = async (content: string) => {
		try {
			setError(null);
			const created = await promptsApi.create({ content });
			setPrompts((prev) => [created, ...prev]);
		} catch {
			const reloaded = await promptsApi.get().catch(() => null);
			const recovered = reloaded && promptsAfterFailedCreate(reloaded, content);
			if (recovered) {
				setPrompts(recovered);
				return;
			}
			throw new Error('Prompt creation failed');
		}
	};

	const handleUpdate = async (id: string, content: string) => {
		const updated = await promptsApi.update(id, { content });
		setPrompts((prev) => prev.map((p) => (p.id === id ? updated : p)));
	};

	const handleDelete = async (id: string) => {
		await promptsApi.delete(id);
		setPrompts((prev) => prev.filter((p) => p.id !== id));
	};

	return (
		<>
			{error ? (
				<div className="shrink-0 border-b border-red-200/90 bg-red-50 px-7 py-3 text-sm text-red-800 sm:px-10 dark:border-red-900/50 dark:bg-red-950/40 dark:text-red-200">
					{t(error)}
				</div>
			) : null}

			<main className="min-h-0 min-w-0 flex-1 overflow-y-auto bg-[linear-gradient(180deg,rgba(255,255,255,1)_0%,rgba(250,250,250,0.6)_100%)] px-7 py-6 sm:px-10 sm:py-7 dark:bg-[linear-gradient(180deg,rgba(9,9,11,1)_0%,rgba(24,24,27,0.5)_100%)]">
				<div className="w-full space-y-5">
					<SettingsSection
						title={t('Custom Prompts')}
						subtitle={t(
							'Default prompt prefixes automatically applied to all user prompts in this account',
						)}
						prompts={prompts}
						loading={loading || Boolean(error)}
						onCreate={handleCreate}
						onUpdate={handleUpdate}
						onDelete={handleDelete}
					/>
					<AcronymsSection />
				</div>
			</main>
		</>
	);
}
