// SPDX-License-Identifier: Apache-2.0

'use client';

import { useState } from 'react';

import { Icon, IconName } from '@/common/icons';
import { InputsSearch } from '@/common/InputsSearch';
import { OwnerLabel } from '@/common/OwnerLabel';
import { Popover } from '@/common/Popover';
import { TOOLBAR_BUTTON } from '@/common/SortMenu';
import type { Owner } from '@/types/owners';
import { useI18n } from '@/i18n';

/** One choice in a filter group. */
export type FilterOption = { value: string; label: string; owner?: Owner; icon?: IconName };

/** One "Filter By" group: its label, its choices, and whether only one may be chosen. */
export type FilterGroup = {
	key: string;
	label: string;
	options: FilterOption[];
	/** Choosing an option replaces the current one instead of adding to it. */
	single?: boolean;
	/** Keep search available even when this group has only a few options. */
	searchable?: boolean;
};

type FilterMenuProps = {
	groups: FilterGroup[];
	/** The chosen values of each group, by group key. */
	selected: Record<string, string[]>;
	onChange: (groupKey: string, values: string[]) => void;
	onReset: () => void;
};

/** "SemaNexus Menu Items": a 32px row with 16px left padding, hovering to the action's light tint. */
const ROW =
	'flex h-8 w-full items-center justify-between pr-2 pl-4 text-left text-sm text-[#4c5054] transition-colors hover:bg-action-light-hover hover:text-action-text dark:text-[#f0f0f3]';

/** A list longer than this gets a search field in its dropdown. */
const SEARCH_THRESHOLD = 8;

const LINK_BUTTON =
	'text-link transition-colors hover:text-link-hover disabled:cursor-default disabled:text-disabled disabled:hover:text-disabled';

const toggled = (values: string[], value: string): string[] =>
	values.includes(value) ? values.filter((held) => held !== value) : [...values, value];

/** One group's dropdown: its options with a tick on each chosen one, and a search field when the list is long. */
const FilterDropdown = ({
	options,
	selected,
	single,
	searchable: forceSearchable = false,
	onChange,
}: {
	options: FilterOption[];
	selected: string[];
	single: boolean;
	searchable?: boolean;
	onChange: (values: string[]) => void;
}) => {
	const { t } = useI18n();
	const [query, setQuery] = useState('');
	const searchable = forceSearchable || options.length > SEARCH_THRESHOLD || query !== '';
	const needle = query.trim().toLowerCase();
	const shown = needle ? options.filter((o) => o.label.toLowerCase().includes(needle)) : options;
	return (
		<div className="absolute top-full right-0 left-0 z-10 mt-1 rounded-lg bg-white shadow-menu dark:bg-[var(--color-surface-default)]">
			{(searchable || (!single && selected.length > 0)) && (
				<>
					<div className="flex items-center justify-between py-1.5 pr-4 pl-4 text-sm">
						<span className="text-[#5a5e64] dark:text-[#b8b8c1]">{t('Filter By')}</span>
						{!single && selected.length > 0 && (
							<button
								type="button"
								className={LINK_BUTTON}
								onClick={() => onChange([])}
							>
								{t('Deselect All')}
							</button>
						)}
					</div>
					{searchable && (
						<div className="px-2 pb-1.5">
							<InputsSearch
								value={query}
								onChange={setQuery}
								aria-label={t('Search filter options')}
								className="w-full"
							/>
						</div>
					)}
				</>
			)}
			<div role="menu" className="max-h-64 overflow-y-auto py-1.5">
				{shown.length === 0 ? (
					<p className="py-1.5 pl-4 text-sm text-[#5a5e64] dark:text-[#b8b8c1]">
						{options.length === 0 ? t('Nothing to filter by') : t('No matches')}
					</p>
				) : (
					shown.map((option) => (
						<button
							key={option.value}
							type="button"
							role="menuitemcheckbox"
							aria-checked={selected.includes(option.value)}
							onClick={() =>
								onChange(
									single
										? selected.includes(option.value)
											? []
											: [option.value]
										: toggled(selected, option.value),
								)
							}
							className={ROW}
						>
							{option.owner ? (
								<OwnerLabel owner={option.owner} inheritColor />
							) : (
								<span className="flex min-w-0 items-center gap-1">
									{option.icon && (
										<Icon
											name={option.icon}
											className="h-6 w-6 shrink-0"
											aria-hidden
										/>
									)}
									<span className="truncate">{option.label}</span>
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

/**
 * The design system's "Filter By" menu behind its 36px toolbar button: a header
 * with a Reset link, then one "SemaNexus Select" pill per group (All, or Filtered)
 * that opens that group's options. The Glossary's filter, shared so every list
 * filters the same way.
 */
export const FilterMenu = ({ groups, selected, onChange, onReset }: FilterMenuProps) => {
	const { t } = useI18n();
	const [expanded, setExpanded] = useState<string | null>(null);
	const active = groups.some((group) => (selected[group.key] ?? []).length > 0);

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
						<span className="text-[#5a5e64] dark:text-[#b8b8c1]">{t('Filter By')}</span>
						{active && (
							<button
								type="button"
								onClick={() => {
									onReset();
									setExpanded(null);
								}}
								className={LINK_BUTTON}
							>
								{t('Reset')}
							</button>
						)}
					</div>
					{groups.map((group) => {
						const chosen = selected[group.key] ?? [];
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
												? 'border-transparent bg-[var(--color-action-button-hover)] text-on-button'
												: 'border-action text-action-text group-hover:border-transparent group-hover:bg-[var(--color-action-button-hover)] group-hover:text-on-button'
										}`}
									>
										{chosen.length === 0 ? t('All') : t('Filtered')}
										<Icon
											name={IconName.ChevronDown}
											className={`h-6 w-6 shrink-0 transition-transform ${isOpen ? 'rotate-180' : ''}`}
										/>
									</span>
								</button>
								{isOpen && (
									<FilterDropdown
										options={group.options}
										selected={chosen}
										single={group.single ?? false}
										searchable={group.searchable}
										onChange={(values) => onChange(group.key, values)}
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
