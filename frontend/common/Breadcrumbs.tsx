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

export type CrumbIconName =
	| 'chat'
	| 'discovery'
	| 'glossary'
	| 'analysis'
	| 'analytics'
	| 'exploration'
	| 'data'
	| 'settings'
	| 'connection'
	| 'zone'
	| 'tag'
	| 'rules'
	| 'file-management'
	| 'semantic-input'
	| 'users'
	| 'key'
	| 'sso'
	| 'import-export'
	| 'theme'
	| 'database'
	| 'schema'
	| 'table'
	| 'column';

export type BreadcrumbItem = {
	label: string;
	href?: string;
	icon?: CrumbIconName;
};

type BreadcrumbsProps = {
	items: BreadcrumbItem[];
};

const CRUMB_MAX_WIDTH = 'max-w-none';

const CRUMB_ICONS: Record<CrumbIconName, IconName> = {
	chat: IconName.ChatBubble,
	discovery: IconName.Discovery,
	glossary: IconName.Terms,
	analysis: IconName.ChartBar,
	analytics: IconName.ChartLine,
	exploration: IconName.Exploration,
	data: IconName.Database,
	settings: IconName.Settings,
	connection: IconName.Connection,
	zone: IconName.Zone,
	tag: IconName.Tag,
	rules: IconName.Pencil,
	'file-management': IconName.Upload,
	'semantic-input': IconName.SemanticFabric,
	users: IconName.Users,
	key: IconName.Key,
	sso: IconName.Access,
	'import-export': IconName.Upload,
	theme: IconName.Theme,
	database: IconName.Database,
	schema: IconName.Schema,
	table: IconName.Table,
	column: IconName.Column,
};

export const Breadcrumbs = ({ items }: BreadcrumbsProps) => {
	const { t } = useI18n();
	return (
		<nav aria-label={t('Breadcrumb')} className="flex min-w-0 items-center gap-1 text-sm">
			{items.map((item, i) => {
				const isLast = i === items.length - 1;
				const icon = item.icon ? (
					<Icon name={CRUMB_ICONS[item.icon]} className="h-4 w-4 shrink-0" aria-hidden />
				) : null;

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
								aria-current={isLast ? 'page' : undefined}
								className={`flex min-w-0 items-center gap-1 ${CRUMB_MAX_WIDTH} text-heading dark:text-zinc-100`}
							>
								{icon}
								<Text text={item.label} />
							</span>
						) : (
							<Link
								href={item.href}
								className={`flex min-w-0 items-center gap-1 rounded px-1 py-1 ${CRUMB_MAX_WIDTH} text-body hover:bg-brand/10 hover:text-brand dark:text-zinc-400 dark:hover:bg-brand-light/10 dark:hover:text-brand-light`}
							>
								{icon}
								<Text text={item.label} />
							</Link>
						)}
					</Fragment>
				);
			})}
		</nav>
	);
};
