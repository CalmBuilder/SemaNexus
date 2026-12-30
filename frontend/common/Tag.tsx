// SPDX-License-Identifier: Apache-2.0

'use client';

import { useI18n } from '@/i18n';
import type { CSSProperties } from 'react';

import { Text } from '@/common/Text';
import { Icon, IconName } from '@/common/icons';

// A tag carries a name, so it is capped and clipped rather than allowed to
// grow: one oversized value would otherwise take over the whole tag list.
const TAG_BASE =
	'inline-flex h-6 min-w-0 max-w-[min(24rem,100%)] items-center overflow-hidden rounded-lg px-2';
// Action-fill green on the tint, not the bright action green: that one reads at
// about 2:1 on the light tint.
const TAG_ACTION = 'bg-[var(--color-action-selected)] text-[var(--color-action-fill)]';
const TAG_ACTION_HOVER = 'hover:bg-action-light-hover hover:text-action-text';
const TAG_OUTLINE = 'border border-[var(--color-action)] bg-transparent text-[var(--color-action)]';
const TAG_GREY_HOVER = 'hover:bg-[var(--color-divider-strong)] hover:text-body';
const TAG_SELECTED = 'bg-[var(--color-divider-strong)] text-body';
const TAG_MUTED = 'bg-[var(--color-menu-divider)] text-secondary';

const accentStyle = (color: string): CSSProperties => ({
	backgroundColor: `${color}26`,
	color,
});

type TagStyleProps = {
	label: string;
	/** Accent colour (hex), for a zone's tag; the action colours are used when omitted. */
	color?: string | null;
	/** Muted grey style, for a disabled zone. */
	muted?: boolean;
	/** Outlined, not filled: a tag that can be picked rather than one already chosen. */
	outline?: boolean;
	/** The grey tag that is currently chosen: one step darker (Grey 300) than a muted tag. */
	selected?: boolean;
	/** 12px text instead of 14px. */
	small?: boolean;
	/** The tag's id: when a rule applies it, a lightning icon follows the label. */
	tagId?: string;
};

/**
 * A tag is clickable, removable, or neither — never both: the two together
 * would be a button inside a button.
 */
export type TagProps = TagStyleProps &
	(
		| {
				/** Makes the whole tag a button; otherwise it is read-only. */
				onClick?: () => void;
				onRemove?: never;
		  }
		| {
				onClick?: never;
				/** Adds a trailing × that calls this. */
				onRemove?: () => void;
		  }
	);

/** The design system's "SemaNexus Tags". */
export const Tag = ({
	label,
	onClick,
	color,
	muted = false,
	outline = false,
	small = false,
	selected = false,
	onRemove,
}: TagProps) => {
	const { t } = useI18n();
	const accent = !muted && color != null && color !== '';
	const interactive = onClick != null;
	const className = [
		TAG_BASE,
		small ? 'text-xs' : 'text-sm',
		selected
			? TAG_SELECTED
			: muted
				? TAG_MUTED
				: accent
					? ''
					: outline
						? TAG_OUTLINE
						: TAG_ACTION,
		// Clickable tags always carry the outline; a tag with no line is not clickable.
		// A muted tag keeps its quiet look until hovered, then takes the same green fill.
		interactive
			? `cursor-pointer border transition-colors ${
					muted || selected ? 'border-transparent' : 'border-[var(--color-action)]'
				}`
			: '',
		// A grey tag darkens to Grey 300 on hover; the others fill with the button green.
		interactive && !accent ? (muted || selected ? TAG_GREY_HOVER : TAG_ACTION_HOVER) : '',
	]
		.filter(Boolean)
		.join(' ');
	const style = accent ? accentStyle(color as string) : undefined;
	const content = <Text text={label} />;

	if (interactive) {
		return (
			<button type="button" onClick={onClick} className={className} style={style}>
				{content}
			</button>
		);
	}
	return (
		<span className={className} style={style}>
			{content}
			{onRemove != null && (
				<button
					type="button"
					onClick={onRemove}
					aria-label={t('Remove {name}', { name: label })}
					title={t('Remove {name}', { name: label })}
					className="-mr-1 ml-1 flex h-4 w-4 shrink-0 cursor-pointer items-center justify-center rounded transition-colors hover:bg-black/10 dark:hover:bg-surface-default/15"
				>
					<Icon name={IconName.CloseXSmall} className="h-6 w-6" aria-hidden />
				</button>
			)}
		</span>
	);
};
