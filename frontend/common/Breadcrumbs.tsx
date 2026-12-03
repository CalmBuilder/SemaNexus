// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : Breadcrumbs.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

'use client';

import Link from 'next/link';
import { Fragment } from 'react';
import { Icon, IconName } from '@/common/icons';
import { Text } from '@/common/Text';
import { useI18n } from '@/i18n';

export type BreadcrumbItem = {
	label: string;
	href?: string;
};

type BreadcrumbsProps = {
	items: BreadcrumbItem[];
};

const CRUMB_MAX_WIDTH = 'max-w-64';

export const Breadcrumbs = ({ items }: BreadcrumbsProps) => {
	const { t } = useI18n();
	return (
		<nav aria-label={t('Breadcrumb')} className="flex min-w-0 items-center gap-1 text-sm">
			{items.map((item, i) => {
				const isLast = i === items.length - 1;

				return (
					<Fragment key={i}>
						{i > 0 && (
							<Icon
								name={IconName.ChevronRight}
								className="h-3.5 w-3.5 shrink-0 text-secondary dark:text-zinc-600"
							/>
						)}
						{isLast || !item.href ? (
							<span
								className={`min-w-0 ${CRUMB_MAX_WIDTH} text-heading dark:text-zinc-100`}
							>
								<Text text={item.label} />
							</span>
						) : (
							<Link
								href={item.href}
								className={`min-w-0 ${CRUMB_MAX_WIDTH} text-body transition-colors hover:text-heading dark:text-zinc-400 dark:hover:text-zinc-100`}
							>
								<Text text={item.label} />
							</Link>
						)}
					</Fragment>
				);
			})}
		</nav>
	);
};
