// SPDX-License-Identifier: Apache-2.0
'use client';

import { usePathname, useRouter } from 'next/navigation';
import { Icon, IconName } from '@/common/icons';
import { useBreadcrumbs } from '@/contexts/BreadcrumbContext';
import { useI18n } from '@/i18n';

export function AccountBackButton() {
	const { t } = useI18n();
	const router = useRouter();
	const pathname = usePathname();
	const { previousPath } = useBreadcrumbs();

	return (
		<button
			type="button"
			className="ml-auto flex shrink-0 items-center gap-1 rounded-md px-3 py-2 text-sm text-link hover:bg-action-light-hover"
			onClick={() => {
				if (previousPath) router.back();
				else router.replace(pathname.startsWith('/settings/') ? '/settings' : '/chat');
			}}
		>
			<Icon name={IconName.ChevronLeft} className="h-5 w-5" aria-hidden />
			{t('Back')}
		</button>
	);
}
