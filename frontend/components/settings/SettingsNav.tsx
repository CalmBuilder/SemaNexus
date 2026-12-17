// SPDX-License-Identifier: Apache-2.0

'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';

import { Icon, IconName } from '@/common/icons';
import { useI18n } from '@/i18n';

type NavItem = { label: string; href: string; icon: IconName };

export type SettingsNavProps = {
	collapsed?: boolean;
};

export const SettingsNav = ({ collapsed = false }: SettingsNavProps) => {
	const { t } = useI18n();
	const pathname = usePathname();
	const sections: { title: string; items: NavItem[] }[] = [
		{
			title: 'Settings',
			items: [
				{ label: 'Zones', href: '/settings/zones', icon: IconName.Zone },
				{ label: 'Tags', href: '/settings/tags', icon: IconName.Tag },
				{ label: 'Rules', href: '/settings/rules', icon: IconName.Pencil },
			],
		},
		{
			title: 'System Configurations',
			items: [
				{ label: 'Connections', href: '/settings/connections', icon: IconName.Connection },
				{
					label: 'File Management',
					href: '/settings/file-management',
					icon: IconName.Upload,
				},
				{
					label: 'Semantic Input',
					href: '/settings/semantic-input',
					icon: IconName.SemanticFabric,
				},
				{ label: 'Configuration', href: '/settings/management', icon: IconName.Settings },
				{ label: 'Themes', href: '/settings/themes', icon: IconName.Theme },
			],
		},
		{
			title: 'User Management',
			items: [
				{ label: 'My Profile', href: '/settings/profile', icon: IconName.UserRole },
				{ label: 'Users', href: '/settings/users', icon: IconName.User },
				{ label: 'Groups', href: '/settings/groups', icon: IconName.Users },
				{ label: 'Single Sign-On', href: '/settings/sso', icon: IconName.Access },
				{
					label: 'Import / Export',
					href: '/settings/import-export',
					icon: IconName.Upload,
				},
			],
		},
	];

	return (
		<nav
			aria-label={t('Settings sections')}
			className={
				collapsed
					? 'flex w-full flex-col gap-3 overflow-y-auto py-3'
					: 'flex min-h-0 flex-1 flex-col gap-4 overflow-y-auto px-3 py-3'
			}
		>
			{sections.map((section) => (
				<div key={section.title} className="flex flex-col gap-1">
					{!collapsed && (
						<p className="px-2 py-1 text-xs text-secondary">{t(section.title)}</p>
					)}
					{section.items.map((item) => {
						const selected =
							pathname === item.href || pathname.startsWith(`${item.href}/`);
						return (
							<Link
								key={item.href}
								href={item.href}
								title={t(item.label)}
								aria-label={t(item.label)}
								aria-current={selected ? 'page' : undefined}
								className={`flex min-h-8 items-center gap-2 rounded-md text-sm transition-colors ${collapsed ? 'justify-center' : 'px-2'} ${selected ? 'bg-brand/15 font-medium text-brand dark:bg-brand-light/15 dark:text-brand-light' : 'text-heading hover:bg-zinc-100 dark:text-zinc-200 dark:hover:bg-zinc-800'}`}
							>
								<Icon name={item.icon} className="h-5 w-5 shrink-0" aria-hidden />
								{!collapsed && <span className="truncate">{t(item.label)}</span>}
							</Link>
						);
					})}
				</div>
			))}
		</nav>
	);
};
