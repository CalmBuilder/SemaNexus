// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : AppTopBar.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

'use client';

import { Breadcrumbs } from '@/common/Breadcrumbs';
import { GlobalSearch } from '@/common/GlobalSearch';
import { ProductBrand } from '@/common/ProductBrand';
import { UserMenu } from '@/common/UserMenu';
import { useBreadcrumbs } from '@/contexts/BreadcrumbContext';
import { LanguageSwitcher } from '@/i18n/LanguageSwitcher';

export const AppTopBar = ({ version }: { version?: string }) => {
	const { items, rightSlot } = useBreadcrumbs();

	return (
		<header className="flex h-[52px] shrink-0 items-center border-b border-zinc-200 bg-white px-4 pr-[40px] dark:border-zinc-800 dark:bg-zinc-950">
			<div className="mr-3 sm:mr-4">
				<ProductBrand variant="header" />
			</div>
			<Breadcrumbs items={items} />
			<div className="ml-auto flex items-center gap-3">
				{rightSlot ? <div className="flex items-center gap-2">{rightSlot}</div> : null}
				<GlobalSearch />
				<LanguageSwitcher />
				<UserMenu version={version} />
			</div>
		</header>
	);
};
