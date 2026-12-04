// SPDX-License-Identifier: Apache-2.0

'use client';

import { Translated, useI18n } from '@/i18n';

import { useState } from 'react';

import { EditActions } from '@/components/dataPage/CatalogListParts';
import { Icon, IconName } from '@/common/icons';
import { InputsSearch } from '@/common/InputsSearch';
import { OwnerLabel } from '@/common/OwnerLabel';
import { Popover } from '@/common/Popover';
import { SortMenu, TOOLBAR_BUTTON } from '@/common/SortMenu';
import { TermSortKey, TermsViewMode } from '@/enums/termsListing';
import { EMPTY_TERM_FILTERS, hasActiveFilters } from '@/lib/termsListing';
import type {
	TermFilterOption,
	TermFilterOptions,
	TermFilters,
	TermsToolbarProps,
} from '@/types/termsListing';

const SORT_OPTIONS = [
	{ key: TermSortKey.Name, label: 'Name' },
	{ key: TermSortKey.Certification, label: 'Certification' },
	{ key: TermSortKey.ColumnAttributes, label: 'Column Attributes' },
	{ key: TermSortKey.SqlAttributes, label: 'SQL Attributes' },
	{ key: TermSortKey.RelatedTerms, label: 'Related Terms' },
];

/** "SemaNexus Menu Items": a 32px row with 16px left padding, hovering to the action's light tint. */
const ROW =
	'flex h-8 w-full items-center justify-between pr-2 pl-4 text-left text-sm text-[#4c5054] transition-colors hover:bg-[#edf6ff] hover:text-[#205ca8] dark:text-[#f0f0f3] dark:hover:bg-[#95c9ff]/12 dark:hover:text-[#95c9ff]';

const FILTER_GROUPS = [
	{ key: 'ownerIds', label: 'Owners', options: 'owners' },
	{ key: 'certifications', label: 'Certification', options: 'certifications' },
	{ key: 'tagIds', label: 'Tags', options: 'tags' },
] as const;

/** A list longer than this gets a search field in its dropdown. */
const SEARCH_THRESHOLD = 8;

const toggled = <T extends string>(values: T[], value: T): T[] =>
	values.includes(value) ? values.filter((held) => held !== value) : [...values, value];

const LINK_BUTTON =
	'text-link transition-colors hover:text-link-hover disabled:cursor-default disabled:text-disabled disabled:hover:text-disabled';

/** One group's dropdown: its options with a tick on each chosen one, and a search field when the list is long. */
const FilterDropdown = ({
	options,
	selected,
	onChange,
	translateLabels = false,
}: {
	options: TermFilterOption[];
	selected: string[];
	onChange: (values: string[]) => void;
	translateLabels?: boolean;
}) => {
	const { t } = useI18n();
	const [query, setQuery] = useState('');
	const searchable = options.length > SEARCH_THRESHOLD;
	const needle = query.trim().toLowerCase();
	const shown = needle ? options.filter((o) => o.label.toLowerCase().includes(needle)) : options;
	return (
		<div className="absolute top-full right-0 left-0 z-10 mt-1 rounded-lg bg-white shadow-menu dark:bg-[var(--color-surface-default)]">
			{searchable && (
				<>
					<div className="py-1.5 pr-4 pl-4 text-sm">
						<span className="text-[#5a5e64] dark:text-[#b8b8c1]">
							<Translated text="Filter By" />
						</span>
					</div>
					<div className="px-2 pb-1.5">
						<InputsSearch
							value={query}
							onChange={setQuery}
							aria-label="Search filter options"
							className="w-full"
						/>
					</div>
				</>
			)}
			<div role="menu" className="max-h-64 overflow-y-auto py-1.5">
				{shown.length === 0 ? (
					<p className="py-1.5 pl-4 text-sm text-[#5a5e64] dark:text-[#b8b8c1]">
						{t(options.length === 0 ? 'Nothing to filter by' : 'No matches')}
					</p>
				) : (
					shown.map((option) => (
						<button
							key={option.value}
							type="button"
							role="menuitemcheckbox"
							aria-checked={selected.includes(option.value)}
							onClick={() => onChange(toggled(selected, option.value))}
							className={ROW}
						>
							{option.owner ? (
								<OwnerLabel owner={option.owner} inheritColor />
							) : (
								<span className="truncate">
									{translateLabels ? t(option.label) : option.label}
								</span>
							)}
							{selected.includes(option.value) && (
								<Icon name={IconName.Checked} className="h-6 w-6 shrink-0" />
							)}
						</button>
					))
				)}
			</div>
		</div>
	);
};

const FilterMenu = ({
	filters,
	onChange,
	options,
}: {
	filters: TermFilters;
	onChange: (filters: TermFilters) => void;
	options: TermFilterOptions;
}) => {
	const { t } = useI18n();
	const [expanded, setExpanded] = useState<string | null>(null);
	const active = hasActiveFilters(filters);

	return (
		<Popover
			className="flex items-center"
			onOpenChange={(open) => {
				if (!open) setExpanded(null);
			}}
			trigger={({ open, toggle }) => (
				<button
					type="button"
					onClick={toggle}
					aria-label={t('Filter')}
					aria-haspopup="dialog"
					aria-expanded={open}
					className={`inline-flex items-center justify-center transition-colors ${TOOLBAR_BUTTON}`}
				>
					<Icon
						name={active ? IconName.FilterFilled : IconName.Filter}
						className="h-6 w-6"
					/>
				</button>
			)}
			surfaceClassName="rounded-lg bg-[var(--color-menu-surface)] shadow-menu"
			panelClassName="w-[211px] py-1.5"
		>
			{() => (
				<div>
					<div className="flex h-7 items-center justify-between pr-4 pl-4 text-sm">
						<span className="text-[#5a5e64] dark:text-[#b8b8c1]">
							<Translated text="Filter By" />
						</span>
						{active && (
							<button
								type="button"
								onClick={() => {
									onChange(EMPTY_TERM_FILTERS);
									setExpanded(null);
								}}
								className={LINK_BUTTON}
							>
								{t('Reset')}
							</button>
						)}
					</div>
					{FILTER_GROUPS.map((group) => {
						const selected: string[] = filters[group.key];
						const isOpen = expanded === group.key;
						return (
							<div key={group.key} className="relative">
								<button
									type="button"
									aria-haspopup="menu"
									aria-expanded={isOpen}
									onClick={() => setExpanded(isOpen ? null : group.key)}
									className="group flex w-full items-center justify-between py-1 pr-3 pl-4 text-left text-sm text-[#4c5054] dark:text-[#f0f0f3]"
								>
									<span>{t(group.label)}</span>
									{/* "SemaNexus Select" pill: 1px action-main border, 12px action-main text, a 24px arrow; fills on hover or while open. */}
									<span
										className={`inline-flex items-center gap-1 rounded-lg border py-px pr-1 pl-2 text-xs leading-[18px] transition-colors ${
											isOpen
												? 'border-transparent bg-[var(--color-action-fill-hover)] text-white dark:text-[#202026]'
												: 'border-[#205ca8] text-[#205ca8] group-hover:border-transparent group-hover:bg-[var(--color-action-fill-hover)] group-hover:text-white dark:border-[#95c9ff] dark:text-[#95c9ff] dark:group-hover:text-[#202026]'
										}`}
									>
										{t(selected.length === 0 ? 'All' : 'Filtered')}
										<Icon
											name={IconName.ChevronDown}
											className={`h-6 w-6 shrink-0 transition-transform ${isOpen ? 'rotate-180' : ''}`}
										/>
									</span>
								</button>
								{isOpen && (
									<FilterDropdown
										options={options[group.options]}
										translateLabels={group.key === 'certifications'}
										selected={selected}
										onChange={(values) =>
											onChange({ ...filters, [group.key]: values })
										}
									/>
								)}
							</div>
						);
					})}
				</div>
			)}
		</Popover>
	);
};

/**
 * The glossary's "Glossary Header" row: the 350px search field, then 36px
 * bordered buttons for Filter By, Sort and the card/table switch.
 */
export const TermsToolbar = ({
	searchQuery,
	onSearchChange,
	filters,
	onFiltersChange,
	filterOptions,
	sortBy,
	direction,
	onSortChange,
	searchActive,
	relevanceSelected,
	onSelectRelevance,
	viewMode,
	onViewModeChange,
	onEdit,
	editing,
}: TermsToolbarProps) => {
	const { t } = useI18n();
	const isCard = viewMode === TermsViewMode.Card;
	return (
		<div className="mb-5 flex flex-wrap items-center justify-between gap-2">
			<InputsSearch
				value={searchQuery}
				onChange={onSearchChange}
				placeholder="Search Terms…"
				aria-label="Search terms"
				className="w-full max-w-[350px]"
			/>
			<div className="flex items-center gap-2">
				<FilterMenu filters={filters} onChange={onFiltersChange} options={filterOptions} />
				<SortMenu<TermSortKey | 'relevance'>
					bordered
					options={
						searchActive
							? [{ key: 'relevance', label: 'Relevance' }, ...SORT_OPTIONS]
							: SORT_OPTIONS
					}
					sortBy={searchActive && relevanceSelected ? 'relevance' : sortBy}
					direction={searchActive && relevanceSelected ? 'asc' : direction}
					onChange={(nextSortBy, nextDirection) => {
						if (nextSortBy !== 'relevance') {
							onSortChange(nextSortBy, nextDirection);
						} else if (relevanceSelected && nextDirection === 'desc') {
							onSortChange(sortBy, nextDirection);
						} else {
							onSelectRelevance();
						}
					}}
				/>
				<button
					type="button"
					onClick={() =>
						onViewModeChange(isCard ? TermsViewMode.Table : TermsViewMode.Card)
					}
					aria-label={t(isCard ? 'Switch to table view' : 'Switch to card view')}
					className={`inline-flex items-center justify-center transition-colors ${TOOLBAR_BUTTON}`}
				>
					<Icon
						name={isCard ? IconName.ViewList : IconName.ViewCard}
						className="h-6 w-6"
					/>
				</button>
				<EditActions onEdit={onEdit} editing={editing} />
			</div>
		</div>
	);
};
