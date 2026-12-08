// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : OwnerLabel.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

'use client';

import { UserAvatar } from '@/common/UserAvatar';
import { Icon, IconName } from '@/common/icons';
import { groupColorClass, groupColorStyle } from '@/lib/owners';
import type { Owner } from '@/types/owners';
import { initials } from '@/lib/initials';
import { useI18n } from '@/i18n';

type OwnerLabelOwner = Pick<Owner, 'name' | 'kind' | 'color' | 'image'>;

export { initials };

/**
 * The design system's "SemaNexus System / Unassigned" avatar: the user glyph on the
 * action tint, drawn from the tokens so it follows the theme and dark mode.
 * Its Hover state is the same artwork on a transparent ground, so the icon takes
 * the row's hover tint instead of painting its own.
 */
const UnassignedIcon = () => {
	return (
		<span
			aria-hidden
			className="inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-action-selected text-action-text"
		>
			<Icon name={IconName.User} className="h-6 w-6" />
		</span>
	);
};

/** The owner's name, or "Unassigned" when the id names nobody. */
export const OwnerLabel = ({
	owner,
	inheritColor = false,
}: {
	owner?: OwnerLabelOwner | null;
	/** No longer changes anything: the unassigned avatar is always the design system's. */
	brandUnassigned?: boolean;
	/** Takes the text colour from the parent instead of the default body tone, so it can follow the parent's hover. */
	inheritColor?: boolean;
}) => {
	const { t } = useI18n();
	if (owner == null) {
		return (
			<span
				className={`inline-flex min-w-0 items-center gap-2 text-sm ${
					inheritColor ? '' : 'text-body'
				}`}
			>
				<UnassignedIcon />
				<span className="truncate">{t('Unassigned')}</span>
			</span>
		);
	}
	return (
		<span
			className={`inline-flex min-w-0 items-center gap-2 text-sm ${
				inheritColor ? '' : 'text-body'
			}`}
		>
			{owner.kind === 'group' ? (
				<span
					className={`inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-light ${groupColorClass(owner.color)}`}
					style={groupColorStyle(owner.color)}
				>
					<Icon name={IconName.Users} className="h-6 w-6" />
				</span>
			) : (
				<UserAvatar size="md" image={owner.image}>
					{initials(owner.name)}
				</UserAvatar>
			)}
			<span className="truncate">{owner.name}</span>
		</span>
	);
};
