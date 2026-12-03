// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : page.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

'use client';

import { Suspense, useState } from 'react';
import { useSearchParams } from 'next/navigation';
import { Button } from '@/common/Button';
import { authClient } from '@/auth/auth-client';
import {
	deliverLoopbackCallback,
	followOAuthRedirect,
	isLoopbackCallback,
} from '@/auth/oauth-loopback';
import { OauthStatus } from '@/app/oauth/OauthStatus';
import { ButtonTheme, Size } from '@/enums/button';
import { ProductBrand } from '@/common/ProductBrand';
import { useI18n } from '@/i18n';
import { LanguageSwitcher } from '@/i18n/LanguageSwitcher';

const ConsentForm = () => {
	const { t } = useI18n();
	const params = useSearchParams();
	const [submitting, setSubmitting] = useState(false);
	const [error, setError] = useState<string | null>(null);
	const [outcome, setOutcome] = useState<'granted' | 'denied' | null>(null);
	const clientId = params.get('client_id') ?? t('the MCP client');
	const scopes = (params.get('scope') ?? '')
		.split(' ')
		.map((scope) => scope.trim())
		.filter(Boolean);

	const submit = async (accept: boolean) => {
		setSubmitting(true);
		setError(null);
		const result = await authClient.oauth2.consent({ accept });
		if (result.data?.redirect && result.data.url) {
			let callback: URL | null = null;
			try {
				callback = new URL(result.data.url, window.location.origin);
			} catch {
				callback = null;
			}
			if (callback && isLoopbackCallback(callback)) {
				await deliverLoopbackCallback(callback.toString());
				setOutcome(accept ? 'granted' : 'denied');
				setSubmitting(false);
				return;
			}
			followOAuthRedirect(result.data.url);
			return;
		}
		setError(t(result.error?.message ?? 'Could not complete authorization.'));
		setSubmitting(false);
	};

	if (outcome === 'granted') {
		return (
			<OauthStatus title={t('Thank You')}>
				{t('Authentication successful. You can close this page.')}
			</OauthStatus>
		);
	}

	if (outcome === 'denied') {
		return (
			<OauthStatus title={t('Authorization Cancelled')}>
				{t('You can close this page and return to the application that started sign-in.')}
			</OauthStatus>
		);
	}

	return (
		<div className="flex w-full max-w-md flex-col gap-5">
			<div className="space-y-2 text-center">
				<h1 className="text-xl font-semibold text-heading dark:text-zinc-100">
					{t('Authorize MCP access')}
				</h1>
				<p className="text-sm text-body dark:text-zinc-400">
					{t('{clientId} is requesting access to SemaNexus as your account.', {
						clientId,
					})}
				</p>
			</div>

			{scopes.length ? (
				<div className="rounded-md border border-zinc-200 p-4 dark:border-zinc-700">
					<p className="mb-2 text-xs font-medium text-body dark:text-zinc-400">
						{t('Requested access')}
					</p>
					<ul className="space-y-1 text-sm text-heading dark:text-zinc-200">
						{scopes.map((scope) => (
							<li key={scope}>{scope}</li>
						))}
					</ul>
				</div>
			) : null}

			{error ? <p className="text-center text-xs text-red-500">{error}</p> : null}

			<div className="flex justify-center gap-3">
				<Button
					theme={ButtonTheme.Minimal}
					size={Size.REGULAR}
					type="button"
					disabled={submitting}
					onClick={() => submit(false)}
				>
					{t('Cancel')}
				</Button>
				<Button
					theme={ButtonTheme.Primary}
					size={Size.REGULAR}
					type="button"
					disabled={submitting}
					onClick={() => submit(true)}
				>
					{submitting ? t('Authorizing…') : t('Authorize')}
				</Button>
			</div>
		</div>
	);
};

const ConsentPage = () => (
	<div className="flex h-full w-full items-center justify-center bg-white p-6 dark:bg-zinc-950">
		<div className="absolute right-4 top-4">
			<LanguageSwitcher />
		</div>
		<div className="flex flex-col items-center gap-6">
			<ProductBrand variant="lockup" />
			<Suspense fallback={null}>
				<ConsentForm />
			</Suspense>
		</div>
	</div>
);

export default ConsentPage;
