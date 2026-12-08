// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : Table.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

'use client';

import { EmptyState } from '@/common/EmptyState';
import { Text } from '@/common/Text';
import { EmptyStateVariant } from '@/enums/emptyState';
import type { TableColumn, TableProps } from '@/types/table';
import { useI18n } from '@/i18n';

const DEFAULT_CONTAINER =
	'overflow-hidden rounded-2xl border border-zinc-200 bg-surface-default shadow-sm dark:border-zinc-800 dark:bg-zinc-900';

export const TABLE_CARD_CONTAINER_CLASSNAME =
	'overflow-hidden rounded-lg border border-zinc-200 bg-surface-default dark:border-zinc-800';

export const TABLE_THEAD_CLASSNAME =
	'border-b border-zinc-200 bg-zinc-100 text-left text-xs font-semibold text-body dark:border-zinc-800 dark:bg-zinc-800 dark:text-secondary';

const DEFAULT_TBODY = 'divide-y divide-zinc-100 dark:divide-zinc-800';

const DEFAULT_ROW = 'transition-colors hover:bg-zinc-50 dark:hover:bg-zinc-800/40';

const cx = (...classes: (string | false | undefined)[]) => classes.filter(Boolean).join(' ');

// Rows without a click handler shouldn't get a hover affordance, even when
// `rowClassName` (or the default) bakes in `hover:`/`dark:hover:` utilities.
const stripHoverClasses = (classes: string): string =>
	classes
		.split(/\s+/)
		.filter((token) => token !== '' && !token.includes('hover:'))
		.join(' ');

// Every table has the design's row heights — 32px headers over 36px rows — so a
// caller's vertical padding and height are dropped and a cell's content is
// centred in the row, whatever it holds.
const withoutVertical = (classes: string): string =>
	classes
		.split(/\s+/)
		.filter((token) => token !== '' && !/^(py|pt|pb|h)-/.test(token))
		.join(' ');

const bodyCellClasses = <T,>(column: TableColumn<T>, cellClassName: string): string =>
	cx(
		withoutVertical(cellClassName),
		'h-9 py-1.5 align-middle',
		column.nowrap && 'whitespace-nowrap',
		column.truncate && (column.maxWidthClass ?? 'max-w-0'),
		column.className,
	);

export const Table = <T,>({
	columns,
	rows,
	rowKey,
	pagination,
	layout = 'fixed',
	textClassName = 'text-sm',
	cellClassName = 'px-4 py-3',
	headerCellClassName,
	minWidthClass,
	containerClassName,
	theadClassName,
	bodyClassName,
	rowClassName,
	scrollClassName,
	className,
	onRowClick,
	rowClickIsPointerShortcut = false,
	emptyMessage,
	emptyIcon,
}: TableProps<T>) => {
	const { t } = useI18n();
	const baseRowClassName = rowClassName ?? DEFAULT_ROW;
	const interactiveRowClassName = onRowClick
		? cx(baseRowClassName, 'cursor-pointer')
		: stripHoverClasses(baseRowClassName);
	// A row answers the keyboard only when it is the sole way into its target.
	const rowIsButton = onRowClick != null && !rowClickIsPointerShortcut;

	if (rows.length === 0) {
		return (
			<div className={cx(containerClassName ?? DEFAULT_CONTAINER, className)}>
				<EmptyState
					variant={EmptyStateVariant.Inline}
					icon={emptyIcon}
					title={emptyMessage ?? '—'}
				/>
			</div>
		);
	}

	const tableElement = (
		<table
			className={cx(
				'w-full',
				layout === 'fixed' && 'table-fixed',
				minWidthClass,
				textClassName,
			)}
		>
			<thead>
				<tr className={theadClassName ?? TABLE_THEAD_CLASSNAME}>
					{columns.map((column) => (
						<th
							key={column.key}
							className={cx(
								withoutVertical(headerCellClassName ?? cellClassName),
								'h-8 py-1 align-middle',
								column.width,
								column.headerClassName,
							)}
						>
							{column.header}
						</th>
					))}
				</tr>
			</thead>
			<tbody className={bodyClassName ?? DEFAULT_TBODY}>
				{rows.map((row, index) => (
					<tr
						key={rowKey(row, index)}
						className={interactiveRowClassName}
						onClick={
							onRowClick
								? (e) => {
										// A modified click asks for another tab or
										// window, which a scripted navigation cannot
										// give — so it is left to a link in the row
										// rather than answered in this one.
										if (e.metaKey || e.ctrlKey || e.shiftKey) return;
										onRowClick(row, index);
									}
								: undefined
						}
						onKeyDown={
							rowIsButton
								? (e) => {
										// Only the row's own keystrokes. Enter and Space
										// belong to whatever is focused, so a nested
										// control — an action menu, a link in a cell —
										// would otherwise have its activation swallowed
										// by `preventDefault` and navigate the row
										// instead.
										if (e.target !== e.currentTarget) return;
										if (e.key === 'Enter' || e.key === ' ') {
											e.preventDefault();
											onRowClick(row, index);
										}
									}
								: undefined
						}
						role={rowIsButton ? 'button' : undefined}
						tabIndex={rowIsButton ? 0 : undefined}
					>
						{columns.map((column) => (
							<td key={column.key} className={bodyCellClasses(column, cellClassName)}>
								{column.truncate ? (
									<Text text={column.title?.(row)} focusable>
										{column.cell(row)}
									</Text>
								) : (
									column.cell(row)
								)}
							</td>
						))}
					</tr>
				))}
			</tbody>
		</table>
	);

	return (
		<div className={cx(containerClassName ?? DEFAULT_CONTAINER, className)}>
			{scrollClassName ? <div className={scrollClassName}>{tableElement}</div> : tableElement}
			{pagination && <TablePager pagination={pagination} t={t} />}
		</div>
	);
};

type TablePagerProps = {
	pagination: NonNullable<TableProps<unknown>['pagination']>;
	t: (key: string, values?: Record<string, string | number>) => string;
};

export const TablePager = ({ pagination, t }: TablePagerProps) => {
	const pageCount = Math.max(1, Math.ceil(pagination.totalItems / pagination.pageSize));
	const firstItemIndex =
		pagination.totalItems === 0 ? 0 : (pagination.page - 1) * pagination.pageSize + 1;
	const lastItemIndex = Math.min(pagination.page * pagination.pageSize, pagination.totalItems);
	const rangeText = pagination.rangeTextFormatFn
		? pagination.rangeTextFormatFn({
				firstItemIndex,
				lastItemIndex,
				totalItems: pagination.totalItems,
			})
		: t('{first}-{last} out of {total}', {
				first: firstItemIndex,
				last: lastItemIndex,
				total: pagination.totalItems,
			});
	const pages = Array.from({ length: pageCount }, (_, index) => index + 1);

	return (
		<div className="flex flex-wrap items-center justify-between gap-3 border-t border-zinc-200 px-4 py-3 text-sm dark:border-zinc-800">
			<nav className="flex items-center gap-1" aria-label={t('Pages')}>
				<button
					type="button"
					disabled={pagination.page <= 1}
					onClick={() => pagination.onPageChange(pagination.page - 1)}
					aria-label={t('Go to previous page')}
					className="rounded border border-zinc-200 px-2 py-1 disabled:cursor-not-allowed disabled:opacity-40 dark:border-zinc-700"
				>
					‹
				</button>
				{pages.map((page) => (
					<button
						key={page}
						type="button"
						aria-current={page === pagination.page ? 'page' : undefined}
						onClick={() => pagination.onPageChange(page)}
						className={cx(
							'rounded border px-2 py-1',
							page === pagination.page
								? 'border-blue-600 bg-blue-600 text-white'
								: 'border-zinc-200 dark:border-zinc-700',
						)}
					>
						{page}
					</button>
				))}
				<button
					type="button"
					disabled={pagination.page >= pageCount}
					onClick={() => pagination.onPageChange(pagination.page + 1)}
					aria-label={t('Go to next page')}
					className="rounded border border-zinc-200 px-2 py-1 disabled:cursor-not-allowed disabled:opacity-40 dark:border-zinc-700"
				>
					›
				</button>
			</nav>
			<span>{rangeText}</span>
		</div>
	);
};
