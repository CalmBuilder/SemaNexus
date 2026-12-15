// SPDX-License-Identifier: Apache-2.0

'use client';

import { NoResults } from '@/common/EmptyState';
import {
	CatalogToolbar,
	RangeFooter,
	TABLE_CELL,
	TABLE_FRAME,
	TABLE_HEADER_CELL,
	LinkRow,
	CARD_SURFACE,
} from './CatalogListParts';
import { useMemo, useState } from 'react';
import Link from 'next/link';
import { Icon, IconName } from '@/common/icons';
import { OwnerLabel } from '@/common/OwnerLabel';
import { OwnersSelect } from '@/common/OwnersSelect';
import { formatDate } from '@/common/date';
import { ConnectionType } from '@/enums/connection';
import { ConnectorView } from '@/enums/connectorList';
import { catalogPathFromFocusId } from '@/lib/data/data-catalog-path';
import { useCatalogView } from '@/lib/data/use-catalog-view';
import { connectorsToCsv, downloadTextFile, searchConnectors } from '@/lib/data/connector-list';
import { findOwner, ownerChoices } from '@/lib/owners';
import { OwnerPermission } from '@/types/owners';
import type {
	ConnectorCardProps,
	ConnectorListProps,
	CardRowProps,
	DataConnectorCardsProps,
	ConnectorEdit,
} from '@/types/dataConnectors';
import type { Database } from '@/types/datasources';
import { Translated, useI18n } from '@/i18n';

const CARD_DATE_FORMAT = 'DD MMM, YYYY';

const dateOrDash = (value: string | null | undefined): string =>
	value ? formatDate(value, CARD_DATE_FORMAT) : '—';

const CardRow = ({ label, children }: CardRowProps) => (
	<div className="flex h-8 items-center justify-between py-0.5 text-sm">
		<span className="min-w-[70px] shrink-0 whitespace-nowrap text-[#5a5e64] dark:text-[#b8b8c1]">
			<Translated text={label} />
		</span>
		<span className="min-w-0 text-[#2b3036] dark:text-[#f0f0f3]">{children}</span>
	</div>
);

/** The icon for a connector's type; the generic database icon when it has none. */
const connectorIcon = (database: Database): IconName =>
	database.dialect === ConnectionType.SNOWFLAKE ? IconName.Snowflake : IconName.Database;

/** The connector's type as text, for assistive technology. */
const connectorTypeLabel = (database: Database): string =>
	database.dialect === ConnectionType.SNOWFLAKE ? 'Snowflake' : 'Database';

/** One connector: its icon and name, then owner, created and last-pulled. */
const ConnectorCard = ({ database, owners, disabled = false }: ConnectorCardProps) => {
	return (
		<Link
			href={catalogPathFromFocusId(database.id)}
			aria-disabled={disabled || undefined}
			tabIndex={disabled ? -1 : undefined}
			onClick={disabled ? (event) => event.preventDefault() : undefined}
			className={`${CARD_SURFACE} flex flex-col gap-3 pt-5`}
			data-testid={`connector-card-${database.name}`}
		>
			<div className="flex items-center pr-3 pl-4">
				<div className="flex min-w-0 items-center gap-1">
					<Icon
						name={connectorIcon(database)}
						className="h-6 w-6 shrink-0 text-[#171b20] dark:text-white"
					/>
					<span className="truncate text-sm text-[#171b20] dark:text-white">
						{database.name}
					</span>
				</div>
			</div>
			<div className="flex flex-col px-5 pb-5">
				<CardRow label="Owner">
					<OwnerLabel owner={findOwner(owners, database.owner_id)} inheritColor />
				</CardRow>
				<CardRow label="Created">{dateOrDash(database.created)}</CardRow>
				<CardRow label="Last Pulled">{dateOrDash(database.pulled)}</CardRow>
			</div>
		</Link>
	);
};

/** The list layout: one row per connector, same fields as the card. */
const ConnectorList = ({ databases, owners, edit }: ConnectorListProps) => {
	return (
		<div className={TABLE_FRAME}>
			<table className="w-full border-collapse text-sm">
				<thead>
					<tr>
						<th className={`${TABLE_HEADER_CELL} w-px text-center`}>
							<Translated text="Type" />
						</th>
						<th className={TABLE_HEADER_CELL}>
							<Translated text="Name" />
						</th>
						<th className={`${TABLE_HEADER_CELL} w-px`}>
							<Translated text="Owner" />
						</th>
						<th className={`${TABLE_HEADER_CELL} w-px`}>
							<Translated text="Created At" />
						</th>
						<th className={`${TABLE_HEADER_CELL} w-px`}>
							<Translated text="Last Pulled" />
						</th>
					</tr>
				</thead>
				<tbody>
					{databases.map((database) => (
						<LinkRow
							key={database.id}
							href={catalogPathFromFocusId(database.id)}
							disabled={edit != null}
						>
							<td className={`${TABLE_CELL} whitespace-nowrap`}>
								<Icon
									name={connectorIcon(database)}
									className="mx-auto h-6 w-6"
									aria-hidden
								/>
								<span className="sr-only">{connectorTypeLabel(database)}</span>
							</td>
							<td className={TABLE_CELL}>
								{edit ? (
									<span>{database.name}</span>
								) : (
									<Link
										href={catalogPathFromFocusId(database.id)}
										className="block truncate"
									>
										{database.name}
									</Link>
								)}
							</td>
							<td className={`${TABLE_CELL} whitespace-nowrap`}>
								{edit?.canEdit(database) ? (
									<OwnersSelect
										owners={ownerChoices(
											owners,
											OwnerPermission.catalog,
											database.owner_id,
										)}
										value={
											(edit.drafts[database.id]?.owner_id !== undefined
												? edit.drafts[database.id].owner_id
												: database.owner_id) ?? ''
										}
										onChange={(next) =>
											edit.onChange(database, {
												owner_id: next === '' ? null : next,
											})
										}
										disabled={edit.disabled}
									/>
								) : (
									<OwnerLabel
										owner={findOwner(owners, database.owner_id)}
										inheritColor
									/>
								)}
							</td>
							<td className={`${TABLE_CELL} whitespace-nowrap`}>
								{dateOrDash(database.created)}
							</td>
							<td className={`${TABLE_CELL} whitespace-nowrap`}>
								{dateOrDash(database.pulled)}
							</td>
						</LinkRow>
					))}
				</tbody>
			</table>
		</div>
	);
};

/** The "All Data" landing page: connectors as cards or a list, with a toolbar. */
export const DataConnectorCards = ({
	databases,
	owners,
	onSaveDatabase,
	canEditDatabase,
}: DataConnectorCardsProps) => {
	const { t } = useI18n();
	const [query, setQuery] = useState('');
	const [view, setView] = useCatalogView();
	const [editing, setEditing] = useState(false);
	const [drafts, setDrafts] = useState<Record<string, ConnectorEdit>>({});
	const [saving, setSaving] = useState(false);
	const [saveError, setSaveError] = useState<string | null>(null);

	const visible = useMemo(() => searchConnectors(databases, query), [databases, query]);
	const dirtyIds = Object.keys(drafts).filter((id) => Object.keys(drafts[id]).length > 0);
	const patchDraft = (database: Database, patch: ConnectorEdit) =>
		setDrafts((current) => ({
			...current,
			[database.id]: { ...current[database.id], ...patch },
		}));
	const discard = () => {
		setEditing(false);
		setDrafts({});
		setSaveError(null);
	};
	const save = async () => {
		if (!onSaveDatabase) return;
		setSaving(true);
		setSaveError(null);
		const saved: string[] = [];
		let failure: string | null = null;
		try {
			for (const id of dirtyIds) {
				const result = await onSaveDatabase(id, drafts[id]);
				if (result.error) {
					failure = result.message ?? 'Failed to save changes';
					break;
				}
				saved.push(id);
			}
		} catch {
			failure = 'Failed to save changes';
		} finally {
			setSaving(false);
		}
		setDrafts((current) => {
			const next = { ...current };
			saved.forEach((id) => {
				delete next[id];
			});
			return next;
		});
		if (failure) {
			setSaveError(failure);
			return;
		}
		setEditing(false);
	};

	const handleDownload = () =>
		downloadTextFile(
			'data-connectors.csv',
			connectorsToCsv(visible, owners),
			'text/csv;charset=utf-8',
		);

	return (
		<div className="flex min-h-full flex-col gap-5 bg-[#f5f7f9] px-10 pt-8 pb-10 dark:bg-[#0b0b0d]">
			<CatalogToolbar
				query={query}
				onQueryChange={setQuery}
				searchPlaceholder="Search Data Models…"
				searchLabel="Search data connectors"
				view={view}
				onViewChange={setView}
				onDownload={handleDownload}
				downloadDisabled={visible.length === 0 || editing}
				onEdit={
					onSaveDatabase && databases.some((database) => canEditDatabase?.(database))
						? () => setEditing(true)
						: undefined
				}
				editing={
					editing
						? {
								onDiscard: discard,
								onSave: () => void save(),
								saving,
								canSave: dirtyIds.length > 0,
							}
						: undefined
				}
			/>
			{saveError && (
				<p role="alert" className="text-sm text-error-text">
					{t(saveError)}
				</p>
			)}
			{visible.length === 0 ? (
				<NoResults className="flex-1" />
			) : (
				<div className="flex flex-1 flex-col justify-between gap-5">
					{view === ConnectorView.List ? (
						<ConnectorList
							databases={visible}
							owners={owners}
							edit={
								editing
									? {
											drafts,
											canEdit: (database) =>
												canEditDatabase?.(database) ?? false,
											onChange: patchDraft,
											disabled: saving,
										}
									: undefined
							}
						/>
					) : (
						<div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
							{visible.map((database) =>
								editing && canEditDatabase?.(database) ? (
									<div
										key={database.id}
										className={`${CARD_SURFACE} flex flex-col gap-3 p-5`}
									>
										<span className="truncate text-sm font-semibold">
											{database.name}
										</span>
										<CardRow label="Owner">
											<OwnersSelect
												owners={ownerChoices(
													owners,
													OwnerPermission.catalog,
													database.owner_id,
												)}
												value={
													(drafts[database.id]?.owner_id !== undefined
														? drafts[database.id].owner_id
														: database.owner_id) ?? ''
												}
												onChange={(next) =>
													patchDraft(database, {
														owner_id: next === '' ? null : next,
													})
												}
												disabled={saving}
											/>
										</CardRow>
										<CardRow label="Created At">
											{dateOrDash(database.created)}
										</CardRow>
										<CardRow label="Last Pulled">
											{dateOrDash(database.pulled)}
										</CardRow>
									</div>
								) : (
									<ConnectorCard
										key={database.id}
										database={database}
										owners={owners}
										disabled={editing}
									/>
								),
							)}
						</div>
					)}
					<RangeFooter count={visible.length} />
				</div>
			)}
		</div>
	);
};
