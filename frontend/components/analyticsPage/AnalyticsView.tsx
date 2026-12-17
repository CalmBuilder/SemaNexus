// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : AnalyticsView.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

'use client';

import { useI18n } from '@/i18n';

import { useEffect, useMemo, useState } from 'react';

import { Button } from '@/common/Button';
import { EmptyState } from '@/common/EmptyState';
import { FilterMenu, type FilterGroup } from '@/common/FilterMenu';
import { InputsSearch } from '@/common/InputsSearch';
import { SortMenu } from '@/common/SortMenu';
import { Size, ButtonTheme } from '@/enums/button';
import { ToastVariant } from '@/enums/toast';
import { Icon, IconName } from '@/common/icons';
import { SkeletonTable } from '@/common/Skeleton';
import { Table } from '@/common/Table';
import { Toast } from '@/common/Toast';
import { UserAvatar } from '@/common/UserAvatar';
import { analyticsApi } from '@/api/analytics';
import { formatDate } from '@/common/date';
import { usePagination } from '@/hooks/usePagination';
import { initials } from '@/lib/initials';
import type { ConversationAnalytics } from '@/types/analytics';
import type { SortDirection, SortMenuOption } from '@/types/sortMenu';
import type { TableColumn } from '@/types/table';

const CSV_HEADERS = ['Timestamp', 'User', 'Source', 'Question', 'Reasoning', 'SQL'];
const escapeCsv = (value: string) => `"${value.replace(/"/g, '""')}"`;

const COLUMNS: TableColumn<ConversationAnalytics>[] = [
	{
		key: 'question_timestamp',
		header: 'Timestamp',
		width: 'w-44',
		nowrap: true,
		className: 'text-body',
		cell: (row) => formatDate(row.question_timestamp),
	},
	{
		key: 'user',
		header: 'User',
		width: 'w-40',
		nowrap: true,
		truncate: true,
		className: 'text-body',
		cell: (row) => (
			<span className="flex min-w-0 items-center gap-1">
				<UserAvatar size="md" image={row.user.image}>
					{initials(row.user.name || row.user.email)}
				</UserAvatar>
				<span className="min-w-0 truncate">{row.user.name || row.user.email}</span>
			</span>
		),
		title: (row) => row.user.name || row.user.email,
	},
	{
		key: 'source',
		header: 'Source',
		width: 'w-40',
		nowrap: true,
		truncate: true,
		className: 'text-body uppercase',
		cell: (row) => row.source ?? '—',
		title: (row) => row.source ?? '',
	},
	{
		key: 'question',
		header: 'Question',
		truncate: true,
		className: 'text-body',
		cell: (row) => row.question,
		title: (row) => row.question ?? '',
	},
	{
		key: 'response',
		header: 'Reasoning',
		truncate: true,
		className: 'text-body',
		cell: (row) => row.response,
		title: (row) => row.response ?? '',
	},
	{
		key: 'sql',
		header: 'SQL',
		truncate: true,
		cell: (row) => row.sql,
		title: (row) => row.sql ?? '',
	},
];

type SortKey = 'timestamp' | 'user' | 'source' | 'question';
type Filters = { users: string[]; sources: string[] };
const EMPTY_FILTERS: Filters = { users: [], sources: [] };
const SORT_OPTIONS: SortMenuOption<SortKey>[] = [
	{ key: 'timestamp', label: 'Timestamp' },
	{ key: 'user', label: 'User' },
	{ key: 'source', label: 'Source' },
	{ key: 'question', label: 'Question' },
];

export const AnalyticsView = () => {
	const { t, locale } = useI18n();
	const dateFormat = locale === 'zh-CN' ? 'YYYY年MM月DD日' : 'MMM DD YYYY';
	const [rows, setRows] = useState<ConversationAnalytics[]>([]);
	const [total, setTotal] = useState(0);
	const [loading, setLoading] = useState(true);
	const [downloading, setDownloading] = useState(false);
	const [error, setError] = useState<string | null>(null);
	// Kept apart from `error`: the table below only renders while `error` is
	// null, so a failed export must not take the rows already on screen with it.
	const [downloadError, setDownloadError] = useState<string | null>(null);
	const [searchQuery, setSearchQuery] = useState('');
	const [filters, setFilters] = useState<Filters>(EMPTY_FILTERS);
	const [sortBy, setSortBy] = useState<SortKey>('timestamp');
	const [direction, setDirection] = useState<SortDirection>('desc');

	useEffect(() => {
		let cancelled = false;

		(async () => {
			setLoading(true);
			const res = await analyticsApi.list();
			if (cancelled) return;
			if (res.error) {
				// The page already on screen is left alone: dropping the total
				// would collapse the pager to page one and send the request for
				// it, so a single failed request would cost two.
				setError(res.message ?? t('Failed to load analytics'));
			} else {
				setError(null);
				setRows(res.data ?? []);
				setTotal(res.total);
			}
			setLoading(false);
		})();

		return () => {
			cancelled = true;
		};
	}, [t]);

	const needle = searchQuery.trim().toLowerCase();
	const visibleRows = useMemo(() => {
		const value = (row: ConversationAnalytics): string => {
			switch (sortBy) {
				case 'timestamp':
					return row.question_timestamp;
				case 'user':
					return row.user.name || row.user.email;
				case 'source':
					return row.source ?? '';
				case 'question':
					return row.question ?? '';
			}
		};
		return rows
			.filter(
				(row) =>
					(needle === '' ||
						[
							row.user.name,
							row.user.email,
							row.source,
							row.question,
							row.response,
							row.sql,
						].some((field) => (field ?? '').toLowerCase().includes(needle))) &&
					(filters.users.length === 0 || filters.users.includes(row.user.id)) &&
					(filters.sources.length === 0 || filters.sources.includes(row.source ?? '')),
			)
			.sort((left, right) => {
				const order = value(left).localeCompare(value(right), undefined, {
					numeric: true,
					sensitivity: 'base',
				});
				return direction === 'asc' ? order : -order;
			});
	}, [rows, needle, filters, sortBy, direction]);

	const filterGroups = useMemo<FilterGroup[]>(() => {
		const accounts = new Map(rows.map((row) => [row.user.id, row.user] as const));
		const counts = new Map<string, number>();
		accounts.forEach((user) => {
			const name = user.name || user.email;
			counts.set(name, (counts.get(name) ?? 0) + 1);
		});
		const users = [...accounts.values()]
			.map((user) => {
				const name = user.name || user.email;
				return {
					value: user.id,
					label: (counts.get(name) ?? 0) > 1 ? `${name} (${user.email})` : name,
				};
			})
			.sort((a, b) => a.label.localeCompare(b.label));
		const sources = [...new Set(rows.map((row) => row.source).filter(Boolean))]
			.sort((a, b) => a.localeCompare(b))
			.map((value) => ({ value, label: value }));
		return [
			{ key: 'users', label: 'User', options: users },
			{ key: 'sources', label: 'Source', options: sources },
		];
	}, [rows]);
	const { skip, pageSize, pagination } = usePagination({
		totalItems: visibleRows.length,
		resetKey: JSON.stringify([needle, filters, sortBy, direction]),
	});
	const pageRows = visibleRows.slice(skip, skip + pageSize);

	const downloadRows = (analytics: ConversationAnalytics[]) => {
		const lines = [
			CSV_HEADERS.join(','),
			...analytics.map((row) =>
				[
					formatDate(row.question_timestamp),
					row.user.name || row.user.email,
					row.source ?? '',
					row.question ?? '',
					row.response ?? '',
					row.sql ?? '',
				]
					.map(escapeCsv)
					.join(','),
			),
		];
		const csv = lines.join('\r\n');

		const blob = new Blob([`\uFEFF${csv}`], { type: 'text/csv;charset=utf-8;' });
		const url = URL.createObjectURL(blob);
		const filename = `semanexus-analytics-${formatDate(Date.now(), 'YYYY-MM')}.csv`;
		const anchor = document.createElement('a');
		anchor.href = url;
		anchor.download = filename;
		document.body.appendChild(anchor);
		anchor.click();
		anchor.remove();
		URL.revokeObjectURL(url);
	};

	const handleDownload = () => {
		setDownloading(true);
		setDownloadError(null);
		try {
			downloadRows(visibleRows);
		} catch {
			setDownloadError(t('Failed to download analytics'));
		} finally {
			setDownloading(false);
		}
	};

	return (
		<div className="flex h-full w-full flex-col bg-surface-default dark:bg-[#0b0b0d]">
			<header className="flex items-center gap-3 border-b border-zinc-200 px-6 py-4 dark:border-zinc-800">
				<Icon name={IconName.ChartLine} className="h-5 w-5 text-body dark:text-zinc-300" />
				<h1 className="text-lg font-semibold tracking-tight text-heading dark:text-zinc-100">
					{t('Analytics')}
				</h1>
				<div className="ml-auto">
					<div className="flex items-center gap-2">
						<InputsSearch
							value={searchQuery}
							onChange={setSearchQuery}
							placeholder={t('Search Analytics…')}
							aria-label={t('Search analytics')}
						/>
						<FilterMenu
							groups={filterGroups}
							selected={filters}
							onChange={(key, values) =>
								setFilters((current) => ({ ...current, [key]: values }))
							}
							onReset={() => setFilters(EMPTY_FILTERS)}
						/>
						<SortMenu
							bordered
							options={SORT_OPTIONS}
							sortBy={sortBy}
							direction={direction}
							onChange={(nextSortBy, nextDirection) => {
								setSortBy(nextSortBy);
								setDirection(nextDirection);
							}}
						/>
						<Button
							theme={ButtonTheme.Primary}
							size={Size.REGULAR}
							type="button"
							onClick={handleDownload}
							disabled={visibleRows.length === 0 || downloading}
							shadow
						>
							{downloading ? t('Preparing download…') : t('Download')}
						</Button>
					</div>
				</div>
			</header>

			<div className="flex-1 overflow-y-auto px-6 py-6">
				{loading && (
					<div role="status" aria-label={t('Loading analytics')}>
						<SkeletonTable columns={6} rows={10} />
					</div>
				)}

				{!loading && error == null && total === 0 && (
					<EmptyState
						icon={IconName.ChartLine}
						title={t('No Analytics Recorded Yet')}
						description={t(
							'Analytics are captured automatically when you send messages in a conversation.',
						)}
					/>
				)}

				{!loading && error == null && total > 0 && visibleRows.length === 0 && (
					<EmptyState
						icon={IconName.Search}
						title={t('No Analytics Match The Search Or Filters')}
					/>
				)}

				{!loading && error == null && pageRows.length > 0 && (
					<Table
						columns={COLUMNS.map((column) => ({
							...column,
							header:
								typeof column.header === 'string'
									? t(column.header)
									: column.header,
							cell:
								column.key === 'question_timestamp'
									? (row: ConversationAnalytics) =>
											formatDate(row.question_timestamp, dateFormat)
									: column.cell,
						}))}
						rows={pageRows}
						rowKey={(row) => row.id}
						pagination={pagination}
					/>
				)}
			</div>

			<Toast
				open={error !== null}
				message={error ?? ''}
				title={t("Couldn't load analytics")}
				variant={ToastVariant.Error}
				onClose={() => setError(null)}
			/>

			<Toast
				open={downloadError !== null}
				message={downloadError ?? ''}
				title={t("Couldn't download analytics")}
				variant={ToastVariant.Error}
				onClose={() => setDownloadError(null)}
			/>
		</div>
	);
};
