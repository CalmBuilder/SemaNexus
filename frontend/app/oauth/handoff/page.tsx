// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : page.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

'use client';

import { Suspense, useEffect } from 'react';
import { useSearchParams } from 'next/navigation';
import { deliverLoopbackCallback, isLoopbackCallback } from '@/auth/oauth-loopback';
import { OauthStatus } from '@/app/oauth/OauthStatus';
import { ProductBrand } from '@/common/ProductBrand';
import { useI18n } from '@/i18n';
import { LanguageSwitcher } from '@/i18n/LanguageSwitcher';

// The page is public and takes its target from the query string, so it only
// ever talks to a loopback listener. Anything else is refused rather than
// navigated to; the server-side rewrite never sends other URLs here.
const callbackError = (target: string | null): string | null => {
	if (!target) return 'Missing callback.';
	try {
		if (!isLoopbackCallback(new URL(target))) return 'Invalid callback.';
	} catch {
		return 'Invalid callback.';
	}
	return null;
};

const HandoffStatus = () => {
	const { t } = useI18n();
	const params = useSearchParams();
	const target = params.get('url');
	const error = callbackError(target);

	useEffect(() => {
		if (error || !target) return undefined;
		void deliverLoopbackCallback(target);
		return undefined;
	}, [error, target]);

	if (error) {
		return <p className="text-center text-sm text-red-500">{t(error)}</p>;
	}

	return (
		<OauthStatus title={t('Thank You')}>
			{t('Authentication successful. You can close this page.')}
		</OauthStatus>
	);
};

const HandoffPage = () => (
	<div className="flex h-full w-full items-center justify-center bg-white p-6 dark:bg-zinc-950">
		<div className="absolute right-4 top-4">
			<LanguageSwitcher />
		</div>
		<div className="flex flex-col items-center gap-6">
			<ProductBrand variant="lockup" />
			<Suspense fallback={null}>
				<HandoffStatus />
			</Suspense>
		</div>
	</div>
);

export default HandoffPage;
