// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : DataDetailsModal.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

'use client';

import { useEffect, useState } from 'react';
import NextLink from 'next/link';

import { datasources } from '@/api/datasources';
import { explorationApi } from '@/api/exploration';
import { termsApi } from '@/api/terms';
import { CertificationBadge } from '@/common/CertificationBadge';
import { TagOverflow } from '@/common/TagOverflow';
import type { CertificationStatus } from '@/enums/certification';
import type { TagChip } from '@/types/tags';
import { Icon, IconName } from '@/common/icons';
import { Button } from '@/common/Button';
import { EmptyState } from '@/common/EmptyState';
import { Size, ButtonTheme } from '@/enums/button';
import { EmptyStateVariant } from '@/enums/emptyState';
import { catalogPathFromFocusId } from '@/lib/data/data-catalog-path';
import type { Column } from '@/types/datasources';
import type { TableExplorationDetails } from '@/types/exploration';
import type { TableColumn } from '@/types/table';
import { SkeletonSqlBlocks, SkeletonTable } from '@/common/Skeleton';
import { SqlBlock } from '@/common/SqlBlock';
import { Table } from '@/common/Table';
import { Text } from '@/common/Text';
import { TextVariant } from '@/enums/text';
import { usePagination } from '@/hooks/usePagination';
import { useI18n } from '@/i18n';
import { Modal } from './Modal';

export type DataDetailsType = 'columns' | 'queries' | 'terms';

/** Minimal data-object reference — decoupled from any specific page's node shape. */
export type DataDetailsModalTarget = {
	id: string;
	name: string;
	databaseId: string;
	schemaId: string;
};

type DataDetailsModalProps = {
	target: DataDetailsModalTarget | null;
	type: DataDetailsType | null;
	onClose: () => void;
};

/** Generic modal for a Table/View's columns, SQL queries, or related Terms. */
export const DataDetailsModal = ({ target, type, onClose }: DataDetailsModalProps) => {
	const { t } = useI18n();
	const [columns, setColumns] = useState<Column[]>([]);
	const [details, setDetails] = useState<TableExplorationDetails>({
		queries: [],
		terms: [],
		terms_total: 0,
	});
	const [detailsTargetId, setDetailsTargetId] = useState<string | null>(null);
	const [columnsTotal, setColumnsTotal] = useState(0);
	const [termMeta, setTermMeta] = useState<{
		key: string;
		items: Record<string, { certification: CertificationStatus; tags: TagChip[] } | null>;
	} | null>(null);
	const [loading, setLoading] = useState(false);
	const [error, setError] = useState<string | null>(null);
	// Columns are read a page at a time, so `columns` already holds one page.
	const columnsPage = usePagination({
		totalItems: columnsTotal,
		resetKey: target?.id ?? null,
	});
	const { skip: columnsSkip, pageSize: columnsPageSize } = columnsPage;
	// Terms are read from the server one page at a time.
	const termsPage = usePagination({
		totalItems: details.terms_total,
		resetKey: target?.id ?? null,
	});

	useEffect(() => {
		if (target == null || type !== 'columns') return undefined;
		let cancelled = false;

		const load = async () => {
			setLoading(true);
			setError(null);
			const response = await datasources.getColumnsForTable(target.id, {
				skip: columnsSkip,
				limit: columnsPageSize,
			});
			if (cancelled) return;
			if (response.error) {
				setError(response.message ?? 'Failed to load columns');
			} else {
				setColumns(response.data ?? []);
				setColumnsTotal(response.total ?? 0);
			}
			setLoading(false);
		};

		void load();
		return () => {
			cancelled = true;
		};
	}, [target, type, columnsSkip, columnsPageSize]);

	useEffect(() => {
		if (target == null || type == null || type === 'columns') return undefined;
		let cancelled = false;

		const load = async () => {
			setLoading(true);
			setError(null);
			const response = await explorationApi.getTableExplorationDetails(target.id, {
				skip: termsPage.skip,
				limit: termsPage.pageSize,
			});
			if (cancelled) return;
			if (response.error) {
				setError(response.message ?? 'Failed to load details');
			} else {
				setDetails(response.data);
				setDetailsTargetId(target.id);
			}
			setLoading(false);
		};

		void load();
		return () => {
			cancelled = true;
		};
	}, [type, target, termsPage.skip, termsPage.pageSize]);

	const termMetaKey = `${target?.id ?? ''}:${details.terms.map((term) => term.id).join(',')}`;
	useEffect(() => {
		if (
			target == null ||
			target.id !== detailsTargetId ||
			type !== 'terms' ||
			details.terms.length === 0
		)
			return undefined;
		let cancelled = false;
		const terms = details.terms;
		void Promise.allSettled(terms.map((term) => termsApi.get(term.id))).then((responses) => {
			if (cancelled) return;
			const items: Record<
				string,
				{ certification: CertificationStatus; tags: TagChip[] } | null
			> = {};
			responses.forEach((response, index) => {
				const value = response.status === 'fulfilled' ? response.value : null;
				items[terms[index].id] =
					value && !value.error && value.data
						? { certification: value.data.certification, tags: value.data.tags ?? [] }
						: null;
			});
			setTermMeta({ key: termMetaKey, items });
		});
		return () => {
			cancelled = true;
		};
	}, [type, target, detailsTargetId, details.terms, termMetaKey]);

	const title = t(type === 'columns' ? 'Columns' : type === 'queries' ? 'SQL Queries' : 'Terms');

	const tableColumns: TableColumn<Column>[] = [
		{
			key: 'column',
			header: t('Name'),
			cell: (row) => row.column_name,
			title: (row) => row.column_name,
			truncate: true,
		},
		{
			key: 'link',
			header: '',
			width: 'w-10',
			cell: (row) =>
				target != null ? (
					<NextLink
						href={catalogPathFromFocusId(
							`${target.databaseId}|${target.schemaId}|${target.id}|${row.id}`,
						)}
						className="flex h-6 w-6 items-center justify-center rounded text-secondary transition-colors hover:bg-zinc-100 hover:text-brand-hover dark:hover:text-brand-light dark:hover:bg-zinc-700"
						aria-label={t('Open {name} in Data', { name: row.column_name })}
						title={t('Open {name} in Data', { name: row.column_name })}
					>
						<Icon name={IconName.ExternalLink} className="h-6 w-6" />
					</NextLink>
				) : null,
		},
	];

	const termTableColumns: TableColumn<TableExplorationDetails['terms'][number]>[] = [
		{ key: 'name', header: t('Name'), width: 'w-48', cell: (row) => row.name },
		{
			key: 'description',
			header: t('Description'),
			cell: (row) => row.description || t('No Description'),
			title: (row) => row.description ?? '',
			truncate: true,
		},
		{
			key: 'certification',
			header: t('Certification'),
			width: 'w-28',
			cell: (row) => {
				const meta = termMeta?.key === termMetaKey ? termMeta.items[row.id] : undefined;
				return meta ? <CertificationBadge status={meta.certification} iconOnly /> : '—';
			},
		},
		{
			key: 'tags',
			header: t('Tags'),
			width: 'w-40',
			cell: (row) => {
				const meta = termMeta?.key === termMetaKey ? termMeta.items[row.id] : undefined;
				return meta ? <TagOverflow tags={meta.tags.map((tag) => tag.name)} /> : '—';
			},
		},
		{
			key: 'link',
			header: '',
			width: 'w-10',
			cell: (row) => (
				<NextLink
					href={`/terms?focus=${encodeURIComponent(row.id)}`}
					className="flex h-6 w-6 items-center justify-center rounded text-secondary transition-colors hover:bg-zinc-100 hover:text-brand-hover dark:hover:text-brand-light dark:hover:bg-zinc-700"
					aria-label={t('Open {name} term', { name: row.name })}
					title={t('Open {name} term', { name: row.name })}
				>
					<Icon name={IconName.ExternalLink} className="h-6 w-6" />
				</NextLink>
			),
		},
	];

	const renderTable = () => {
		if (type === 'columns') {
			return (
				<Table
					columns={tableColumns}
					rows={columns}
					rowKey={(row) => row.id}
					pagination={columnsPage.pagination}
					containerClassName="overflow-hidden rounded-lg border border-zinc-200 dark:border-zinc-700"
					emptyMessage={t('No Columns')}
				/>
			);
		}

		if (type === 'queries') {
			if (details.queries.length === 0) {
				return (
					<EmptyState variant={EmptyStateVariant.Inline} title={t('No SQL Queries')} />
				);
			}
			return (
				<ul className="space-y-4">
					{details.queries.map((query, index) => (
						<li key={query.id || `${index}`}>
							<SqlBlock
								sql={query.sql}
								label={t('Query {number}', { number: index + 1 })}
							/>
						</li>
					))}
				</ul>
			);
		}

		return (
			<Table
				columns={termTableColumns}
				rows={details.terms}
				rowKey={(row) => row.id}
				pagination={termsPage.pagination}
				containerClassName="overflow-hidden rounded-lg border border-zinc-200 dark:border-zinc-700"
				emptyMessage={t('No Terms')}
			/>
		);
	};

	// Queries arrive as a list of SQL cards, the other two tabs as a table, so
	// the placeholder follows whichever one is about to appear.
	const renderSkeleton = () => {
		if (type === 'queries') return <SkeletonSqlBlocks />;
		return type === 'columns' ? (
			<SkeletonTable columns={tableColumns.length} rows={columnsPage.pageRowCount} />
		) : (
			<SkeletonTable columns={termTableColumns.length} rows={termsPage.pageRowCount} />
		);
	};

	return (
		<Modal open={target != null && type != null} onClose={onClose} className="w-full max-w-4xl">
			<header className="flex items-center justify-between border-b border-zinc-200 px-5 py-4 dark:border-zinc-700">
				<div className="flex min-w-0 items-center gap-2">
					<Icon
						name={
							type === 'columns'
								? IconName.Column
								: type === 'terms'
									? IconName.Terms
									: IconName.Link
						}
						className="h-6 w-6 shrink-0 text-body"
					/>
					<Text as="h2" variant={TextVariant.Heading}>
						{target?.name} ({title})
					</Text>
				</div>
				<Button
					theme={ButtonTheme.IconNeutral}
					size={Size.SMALL}
					iconOnly
					type="button"
					onClick={onClose}
					aria-label={t('Close {name}', { name: title })}
				>
					<Icon name={IconName.Close} className="h-6 w-6" />
				</Button>
			</header>
			<div className="max-h-[70dvh] overflow-y-auto p-5">
				{loading ? (
					<div role="status" aria-label={t('Loading {name}', { name: title })}>
						{renderSkeleton()}
					</div>
				) : error != null ? (
					<p className="text-sm text-red-600 dark:text-red-300">{t(error)}</p>
				) : (
					renderTable()
				)}
			</div>
		</Modal>
	);
};
