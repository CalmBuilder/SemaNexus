// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : AppTopBar.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

'use client';

import { useRef, useState } from 'react';
import { Breadcrumbs } from '@/common/Breadcrumbs';
import { GlobalSearch } from '@/common/GlobalSearch';
import { ProductBrand } from '@/common/ProductBrand';
import { UserMenu } from '@/common/UserMenu';
import { useBreadcrumbs } from '@/contexts/BreadcrumbContext';
import { LanguageSwitcher } from '@/i18n/LanguageSwitcher';
import { LogoGame } from '@/common/LogoGame';
import { launchConfetti } from '@/lib/confetti';

export const AppTopBar = ({ version }: { version?: string }) => {
	const { items, rightSlot } = useBreadcrumbs();
	const logoRef = useRef<HTMLButtonElement>(null);
	const clicks = useRef({ count: 0, last: 0 });
	const [gameOpen, setGameOpen] = useState(false);
	const handleLogoClick = () => {
		const now = Date.now();
		clicks.current.count = now - clicks.current.last > 1500 ? 1 : clicks.current.count + 1;
		clicks.current.last = now;
		if (clicks.current.count === 3) launchConfetti();
		if (clicks.current.count >= 10) {
			clicks.current.count = 0;
			setGameOpen(true);
		}
	};

	return (
		<header className="flex h-[52px] shrink-0 items-center justify-between border-b border-zinc-200 bg-white px-3 pr-5 dark:border-zinc-800 dark:bg-zinc-950">
			<div className="flex min-w-0 items-center gap-3">
				<button
					ref={logoRef}
					type="button"
					onClick={handleLogoClick}
					aria-label="SemaNexus"
					className="cursor-default"
				>
					<ProductBrand variant="header" />
				</button>
				<Breadcrumbs items={items} />
			</div>
			<div className="ml-auto flex shrink-0 items-center gap-3">
				{rightSlot ? <div className="flex items-center gap-2">{rightSlot}</div> : null}
				<GlobalSearch />
				<LanguageSwitcher />
				<UserMenu version={version} />
			</div>
			{gameOpen && <LogoGame onClose={() => setGameOpen(false)} returnFocusRef={logoRef} />}
		</header>
	);
};
