// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : InviteSetPassword.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { invitationsApi } from '@/api/invitations';
import { authApi } from '@/api/auth';
import { Button } from '@/common/Button';
import { Size, ButtonTheme } from '@/enums/button';
import { InvitationKind } from '@/enums/invitation';
import { ProductBrand } from '@/common/ProductBrand';
import { useI18n } from '@/i18n';
import { LanguageSwitcher } from '@/i18n/LanguageSwitcher';

const inputClass =
	'w-full rounded-md border border-zinc-300 bg-white px-3 py-2 text-sm text-body outline-none transition-colors placeholder:text-secondary focus:border-brand dark:focus:border-brand-light focus:ring-2 focus:ring-brand/30 dark:border-zinc-600 dark:bg-zinc-900 dark:text-zinc-300';

const MIN_PASSWORD_LENGTH = 8;
const MAX_PASSWORD_LENGTH = 128;

type InviteSetPasswordProps = {
	token: string;
	email: string;
	kind: InvitationKind;
};

export const InviteSetPassword = ({ token, email, kind }: InviteSetPasswordProps) => {
	const { t } = useI18n();
	const router = useRouter();
	const [password, setPassword] = useState('');
	const [confirm, setConfirm] = useState('');
	const [error, setError] = useState<string | null>(null);
	const [submitting, setSubmitting] = useState(false);
	const [savedWithoutSession, setSavedWithoutSession] = useState(false);

	const handleSubmit = async (event: React.FormEvent) => {
		event.preventDefault();
		if (password !== confirm) {
			setError(t('Passwords do not match.'));
			return;
		}
		if (password.length < MIN_PASSWORD_LENGTH) {
			setError(
				t('Password must be at least {count} characters.', { count: MIN_PASSWORD_LENGTH }),
			);
			return;
		}
		if (password.length > MAX_PASSWORD_LENGTH) {
			setError(
				t('Password must be at most {count} characters.', { count: MAX_PASSWORD_LENGTH }),
			);
			return;
		}

		setSubmitting(true);
		setError(null);
		const accepted = await invitationsApi.accept(token, password);
		if (accepted.error) {
			setError(t(accepted.message ?? 'Could not accept the invitation.'));
			setSubmitting(false);
			return;
		}

		const signedIn = await authApi.signInWithPassword(email, password);
		if (signedIn.error) {
			setSavedWithoutSession(true);
			setSubmitting(false);
			return;
		}

		router.push('/chat');
		router.refresh();
	};

	return (
		<div className="flex h-full w-full items-center justify-center bg-white p-6 dark:bg-zinc-950">
			<div className="absolute right-4 top-4">
				<LanguageSwitcher />
			</div>
			<div className="flex w-full max-w-sm flex-col items-center gap-6">
				<ProductBrand variant="lockup" />
				{savedWithoutSession ? (
					<div className="flex w-full flex-col gap-4">
						<p className="text-sm text-body dark:text-zinc-300">
							{kind === InvitationKind.Reset
								? t('Password updated. Sign in to continue.')
								: t('Account created. Sign in to continue.')}
						</p>
						<Button
							theme={ButtonTheme.Primary}
							size={Size.REGULAR}
							type="button"
							onClick={() => router.push('/login')}
						>
							{t('Sign in')}
						</Button>
					</div>
				) : (
					<form
						onSubmit={(event) => void handleSubmit(event)}
						className="flex w-full flex-col gap-4"
					>
						<p className="text-xs text-secondary dark:text-zinc-400">
							{kind === InvitationKind.Reset
								? t('Set a new password for {email}.', { email })
								: t('Set a password for {email} to finish joining.', { email })}
						</p>
						<div className="flex flex-col gap-1.5">
							<label
								htmlFor="invite-email"
								className="text-xs font-medium text-body dark:text-zinc-400"
							>
								{t('Email')}
							</label>
							<input
								id="invite-email"
								type="email"
								readOnly
								value={email}
								className={`${inputClass} cursor-not-allowed bg-zinc-50 dark:bg-zinc-800/60`}
							/>
						</div>
						<div className="flex flex-col gap-1.5">
							<label
								htmlFor="invite-password"
								className="text-xs font-medium text-body dark:text-zinc-400"
							>
								{t('Password')}
							</label>
							<input
								id="invite-password"
								type="password"
								required
								minLength={MIN_PASSWORD_LENGTH}
								maxLength={MAX_PASSWORD_LENGTH}
								autoComplete="new-password"
								value={password}
								onChange={(event) => setPassword(event.target.value)}
								className={inputClass}
							/>
						</div>
						<div className="flex flex-col gap-1.5">
							<label
								htmlFor="invite-password-confirm"
								className="text-xs font-medium text-body dark:text-zinc-400"
							>
								{t('Confirm password')}
							</label>
							<input
								id="invite-password-confirm"
								type="password"
								required
								minLength={MIN_PASSWORD_LENGTH}
								maxLength={MAX_PASSWORD_LENGTH}
								autoComplete="new-password"
								value={confirm}
								onChange={(event) => setConfirm(event.target.value)}
								className={inputClass}
							/>
						</div>
						{error ? <p className="text-xs text-red-500">{error}</p> : null}
						<Button
							theme={ButtonTheme.Primary}
							size={Size.REGULAR}
							type="submit"
							disabled={submitting}
						>
							{submitting
								? t('Saving…')
								: kind === InvitationKind.Reset
									? t('Save password')
									: t('Create password')}
						</Button>
					</form>
				)}
			</div>
		</div>
	);
};
