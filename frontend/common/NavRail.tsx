// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : NavRail.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { Icon, IconName } from '@/common/icons';
import { useI18n } from '@/i18n';

type NavItem = {
	icon: IconName;
	href: string;
	label: string;
	adminOnly?: boolean;
};

const navItems: NavItem[] = [
	{ icon: IconName.ChatBubble, href: '/chat', label: 'Chat' },
	{ icon: IconName.Discovery, href: '/discovery', label: 'Discovery' },
	{ icon: IconName.Terms, href: '/terms', label: 'Glossary' },
	{ icon: IconName.ChartBar, href: '/analysis', label: 'Analysis' },
	{ icon: IconName.Exploration, href: '/exploration', label: 'Exploration' },
	{ icon: IconName.Database, href: '/data', label: 'Data' },
	{ icon: IconName.ChartLine, href: '/analytics', label: 'Analytics', adminOnly: true },
	// Settings is admin-only and now also contains Users and Single Sign-On
	// (see app/settings/*). Viewers don't see it.
	{ icon: IconName.Settings, href: '/settings', label: 'Settings', adminOnly: true },
];

export const NavRail = ({
	isAdmin = false,
	showAnalysis = true,
}: {
	isAdmin?: boolean;
	showAnalysis?: boolean;
}) => {
	const pathname = usePathname();
	const { t } = useI18n();
	const visibleItems = navItems.filter(
		(item) => (!item.adminOnly || isAdmin) && (showAnalysis || item.href !== '/analysis'),
	);

	return (
		<nav className="relative h-full w-[60px] shrink-0 border-r border-zinc-200 bg-white dark:border-zinc-800 dark:bg-zinc-950">
			<div className="group/rail absolute inset-y-0 left-0 flex w-full flex-col gap-3 overflow-hidden bg-white px-3 py-4 hover:z-30 hover:w-56 hover:shadow-lg focus-within:z-30 focus-within:w-56 focus-within:shadow-lg dark:bg-zinc-950">
				{visibleItems.map((item) => {
					const isActive = pathname === item.href || pathname.startsWith(`${item.href}/`);
					return (
						<Link
							key={item.href}
							href={item.href}
							title={t(item.label)}
							aria-label={t(item.label)}
							aria-current={isActive ? 'page' : undefined}
							className={`flex h-9 w-full shrink-0 items-center overflow-hidden rounded-lg outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-brand ${
								isActive
									? 'bg-brand/15 text-brand dark:bg-brand-light/15 dark:text-brand-light'
									: 'text-body hover:bg-zinc-100 hover:text-heading dark:text-zinc-300 dark:hover:bg-zinc-800 dark:hover:text-zinc-100'
							}`}
						>
							<span className="flex size-9 shrink-0 items-center justify-center">
								<Icon name={item.icon} className="h-5 w-5" aria-hidden />
							</span>
							<span className="invisible min-w-0 flex-1 truncate whitespace-nowrap pr-3 text-sm font-medium group-hover/rail:visible group-focus-within/rail:visible">
								{t(item.label)}
							</span>
						</Link>
					);
				})}
			</div>
		</nav>
	);
};
