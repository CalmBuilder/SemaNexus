// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : layout.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useI18n } from '@/i18n';

const tabs = [
	{ href: '/settings/users', label: 'Users' },
	{ href: '/settings/sso', label: 'Single Sign-On' },
];

const AdminLayout = ({ children }: { children: React.ReactNode }) => {
	const { t } = useI18n();
	const pathname = usePathname();

	return (
		<div className="flex h-full flex-col">
			<div className="flex gap-1 border-b border-zinc-200 px-6 pt-3 dark:border-zinc-800">
				{tabs.map((tab) => {
					const active = pathname.startsWith(tab.href);
					return (
						<Link
							key={tab.href}
							href={tab.href}
							className={`rounded-t-md border-b-2 px-3 py-2 text-sm font-semibold transition-colors ${
								active
									? 'border-brand text-brand dark:text-brand-light'
									: 'border-transparent text-secondary hover:text-body dark:hover:text-zinc-300'
							}`}
						>
							{t(tab.label)}
						</Link>
					);
				})}
			</div>
			<div className="min-h-0 flex-1">{children}</div>
		</div>
	);
};

export default AdminLayout;
