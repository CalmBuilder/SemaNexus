// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : page.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

'use client';

import { Suspense, useEffect, useState } from 'react';
import Image from 'next/image';
import { useRouter, useSearchParams } from 'next/navigation';
import { Button } from '@/common/Button';
import { Icon, IconName } from '@/common/icons';
import { Spinner } from '@/common/Spinner';
import { Size, ButtonTheme } from '@/enums/button';
import { SkeletonBlock } from '@/common/Skeleton';
import { authApi, type SsoProvider } from '@/api/auth';
import { useSession } from '@/auth/auth-client';
import { resumeAuthorizeFromApp } from '@/auth/oauth-loopback';
import { SkeletonVariant } from '@/enums/skeleton';
import { ProductBrand } from '@/common/ProductBrand';
import { PRODUCT_NAME } from '@/constants/brand';
import { useI18n } from '@/i18n';
import { LanguageSwitcher } from '@/i18n/LanguageSwitcher';

const inputClass =
	'h-12 w-full rounded-xl border border-slate-300 bg-slate-50/60 pr-4 pl-11 text-base text-slate-900 outline-none transition-[border-color,box-shadow] focus:border-brand focus:ring-3 focus:ring-brand/15 dark:border-slate-600 dark:bg-slate-950/50 dark:text-slate-100 dark:focus:border-brand-light dark:focus:ring-brand-light/20';

const fieldIconClass =
	'pointer-events-none absolute top-1/2 left-3.5 size-4 -translate-y-1/2 text-slate-500 group-focus-within:text-brand dark:text-slate-400 dark:group-focus-within:text-brand-light';

const LoginLoading = () => {
	const { t } = useI18n();
	return (
		<div
			className="w-full space-y-5 motion-reduce:[&_*]:animate-none"
			role="status"
			aria-label={t('Loading sign-in options')}
		>
			<div className="space-y-2">
				<SkeletonBlock className="h-5 w-12" />
				<SkeletonBlock variant={SkeletonVariant.RECTANGLE} className="h-12 w-full" />
			</div>
			<div className="space-y-2">
				<SkeletonBlock className="h-5 w-12" />
				<SkeletonBlock variant={SkeletonVariant.RECTANGLE} className="h-12 w-full" />
			</div>
			<SkeletonBlock variant={SkeletonVariant.RECTANGLE} className="h-12 w-full" />
		</div>
	);
};

// An MCP client sends a user here to sign in, by way of an authorize request
// that arrived without a session (see the `mcp` plugin's `loginPage` in
// auth/auth.ts). Its OAuth parameters come along on the query string, and
// signing in has to hand the user back to the authorize endpoint with them —
// otherwise the browser lands on /chat and the client that started the flow
// waits for a code that will never come.
const AUTHORIZE_PATH = '/api/auth/oauth2/authorize';

const resumeAuthorize = (params: URLSearchParams): string | null =>
	params.has('client_id') && params.get('response_type') === 'code'
		? `${AUTHORIZE_PATH}?${params.toString()}`
		: null;

const LoginForm = () => {
	const { t } = useI18n();
	const router = useRouter();
	const params = useSearchParams();
	const next = params.get('next') || resumeAuthorize(params) || '/chat';

	// The authorize endpoint is a route handler, not a page. Resume it with a
	// same-origin fetch so a loopback redirect_uri stays on the SemaNexus thank-you
	// page instead of Chrome following localhost:8787.
	const goTo = (destination: string) => {
		if (destination.startsWith('/api/')) {
			void resumeAuthorizeFromApp(destination);
			return;
		}
		router.push(destination);
	};

	const [email, setEmail] = useState('');
	const [password, setPassword] = useState('');
	const [error, setError] = useState<string | null>(null);
	const [submitting, setSubmitting] = useState(false);
	const [providers, setProviders] = useState<SsoProvider[]>([]);
	const [providersLoaded, setProvidersLoaded] = useState(false);
	// When SSO is configured, SSO is the only option shown by default. This
	// toggles the email/password fallback ("backdoor") so the local bootstrap
	// admin can still sign in if the SSO provider is unreachable.
	const [showPasswordLogin, setShowPasswordLogin] = useState(false);

	// Authoritative session check (validates the cookie server-side and clears
	// it if invalid). Used to send an already-authenticated user to their
	// destination — the middleware no longer bounces cookie-bearing requests off
	// /login, since a stale cookie there would loop against requireUser().
	const { data: session, isPending: sessionPending } = useSession();

	useEffect(() => {
		authApi
			.listProviders()
			.then(setProviders)
			.finally(() => setProvidersLoaded(true));
	}, []);

	useEffect(() => {
		if (!session) return;
		if (next.startsWith('/api/')) {
			void resumeAuthorizeFromApp(next);
			return;
		}
		router.replace(next);
	}, [session, router, next]);

	const ssoEnabled = providers.length > 0;

	const handleSubmit = async (event: React.FormEvent) => {
		event.preventDefault();
		setSubmitting(true);
		setError(null);
		const result = await authApi.signInWithPassword(email, password);
		if (result.error) {
			setError(t(result.error.message ?? 'Invalid email or password.'));
			setSubmitting(false);
			return;
		}
		goTo(next);
		router.refresh();
	};

	const handleSso = (providerId: string) => {
		authApi.signInWithProvider(providerId, next);
	};

	// The password "backdoor" — reachable via /login?password (or the link
	// below) so the local admin can still sign in if SSO is down.
	const passwordMode = showPasswordLogin || params.has('password');

	// Avoid flashing the form before we know whether SSO is configured, and while
	// an already-authenticated user is being redirected to their destination.
	if (!providersLoaded || sessionPending || session) {
		return <LoginLoading />;
	}

	// SSO configured: show a "Sign In with SSO" button (no auto-login) so the
	// user explicitly starts the flow, plus the password backdoor for the local
	// bootstrap admin.
	if (ssoEnabled && !passwordMode) {
		return (
			<div className="flex w-full flex-col gap-3">
				{providers.map((provider) => (
					<Button
						theme={ButtonTheme.Primary}
						size={Size.LARGE}
						iconPosition="right"
						key={provider.provider_id}
						type="button"
						onClick={() => handleSso(provider.provider_id)}
					>
						{t('Sign In with SSO')}
						<Icon name={IconName.ChevronRight} className="size-4" aria-hidden />
					</Button>
				))}
				<Button
					theme={ButtonTheme.Minimal}
					size={Size.REGULAR}
					type="button"
					onClick={() => {
						setError(null);
						setShowPasswordLogin(true);
					}}
				>
					{t('Sign In with Password')}
				</Button>
			</div>
		);
	}

	// No SSO configured, or the admin chose the password fallback.
	return (
		<form onSubmit={handleSubmit} className="flex w-full flex-col gap-5">
			<div className="flex flex-col gap-2">
				<label
					htmlFor="email"
					className="text-sm font-medium text-slate-700 dark:text-slate-200"
				>
					{t('Email')}
				</label>
				<div className="group relative">
					<input
						id="email"
						type="email"
						autoComplete="email"
						required
						value={email}
						onChange={(event) => setEmail(event.target.value)}
						className={inputClass}
					/>
					<Icon name={IconName.User} className={fieldIconClass} aria-hidden />
				</div>
			</div>
			<div className="flex flex-col gap-2">
				<label
					htmlFor="password"
					className="text-sm font-medium text-slate-700 dark:text-slate-200"
				>
					{t('Password')}
				</label>
				<div className="group relative">
					<input
						id="password"
						type="password"
						autoComplete="current-password"
						required
						value={password}
						onChange={(event) => setPassword(event.target.value)}
						className={inputClass}
					/>
					<Icon name={IconName.Key} className={fieldIconClass} aria-hidden />
				</div>
			</div>

			{error ? (
				<p
					role="alert"
					className="rounded-lg border border-red-200 bg-red-50 px-3 py-2.5 text-sm text-red-800 dark:border-red-900/70 dark:bg-red-950/45 dark:text-red-200"
				>
					{error}
				</p>
			) : null}

			<Button
				theme={ButtonTheme.Primary}
				size={Size.LARGE}
				iconPosition="right"
				type="submit"
				loading={submitting}
			>
				{submitting ? t('Signing in…') : t('Sign in')}
				{submitting ? (
					<Spinner className="size-4" />
				) : (
					<Icon name={IconName.ChevronRight} className="size-4" aria-hidden />
				)}
			</Button>

			{ssoEnabled ? (
				<Button
					theme={ButtonTheme.Minimal}
					size={Size.REGULAR}
					type="button"
					onClick={() => {
						setError(null);
						setShowPasswordLogin(false);
					}}
				>
					{t('Back to SSO')}
				</Button>
			) : null}
		</form>
	);
};

const LoginPage = () => {
	const { t } = useI18n();

	return (
		<main className="w-full flex-1 bg-[#edf3f9] dark:bg-[#0a1220]">
			<div className="mx-auto flex min-h-svh w-full max-w-[96rem] flex-col p-4 sm:p-6 lg:px-8">
				<header className="mb-4 flex items-center justify-between gap-3 sm:mb-5">
					<div className="w-[min(54vw,11.5rem)] shrink-0 sm:w-56">
						<ProductBrand variant="lockup" />
					</div>
					<div className="[&_select]:min-h-10 [&_select]:rounded-lg [&_select]:px-3 [&_select:focus-visible]:outline-2 [&_select:focus-visible]:outline-offset-2 [&_select:focus-visible]:outline-brand dark:[&_select:focus-visible]:outline-brand-light">
						<LanguageSwitcher />
					</div>
				</header>

				<div className="grid flex-1 content-start gap-3 sm:gap-5 lg:grid-cols-[minmax(0,1.14fr)_minmax(0,1fr)] lg:content-stretch">
					<div className="relative isolate flex min-h-36 flex-col justify-center overflow-hidden rounded-2xl bg-[#081b34] sm:min-h-44 lg:min-h-[32rem] lg:justify-end lg:rounded-3xl">
						<div className="absolute top-1/2 right-0 h-[260px] w-[208px] -translate-y-[42%] sm:h-[348px] sm:w-[278px] lg:inset-0 lg:size-full lg:translate-y-0">
							<Image
								src="/brand/semanexus-login.webp"
								alt=""
								fill
								sizes="(min-width: 1536px) 775px, (min-width: 1024px) 54vw, (min-width: 640px) 278px, 208px"
								loading="eager"
								className="object-cover object-center"
							/>
						</div>
						<div
							aria-hidden
							className="absolute inset-0 bg-linear-to-r from-[#081b34] from-20% via-[#081b34]/55 via-47% to-transparent lg:bg-linear-to-t lg:from-[#051326] lg:from-0% lg:via-[#051326]/20 lg:via-29%"
						/>
						<p className="relative max-w-[53%] px-5 py-5 text-xl leading-snug font-semibold tracking-tight text-balance text-white before:mb-2.5 before:block before:h-px before:w-7 before:bg-cyan-300 sm:pl-7 sm:text-2xl lg:m-9 lg:max-w-xl lg:p-0 lg:text-4xl lg:before:mb-4 lg:before:w-12 xl:m-11 xl:text-[2.65rem]">
							{t('Shared business definitions across data sources')}
						</p>
					</div>

					<section
						aria-labelledby="sign-in-title"
						className="flex min-w-0 items-center justify-center rounded-2xl border border-slate-200 bg-white px-5 py-6 shadow-[0_8px_28px_#0d31500a] sm:px-10 sm:py-10 lg:rounded-3xl dark:border-slate-700/75 dark:bg-[#101b2b] [&_button]:min-h-11 [&_button[type=submit]]:min-h-12 [&_button:focus-visible]:outline-2 [&_button:focus-visible]:outline-offset-2 [&_button:focus-visible]:outline-brand dark:[&_button:focus-visible]:outline-brand-light"
					>
						<div className="w-full max-w-[23rem]">
							<h1
								id="sign-in-title"
								className="mb-6 text-2xl font-semibold tracking-tight text-brand-deep sm:mb-8 sm:text-[2.25rem] dark:text-slate-100"
							>
								{t('Sign in to {name}', { name: PRODUCT_NAME })}
							</h1>
							<Suspense fallback={<LoginLoading />}>
								<LoginForm />
							</Suspense>
						</div>
					</section>
				</div>
			</div>
		</main>
	);
};

export default LoginPage;
