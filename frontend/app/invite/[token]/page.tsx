// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : page.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import { ProductBrand } from '@/common/ProductBrand';
import { LanguageSwitcher } from '@/i18n/LanguageSwitcher';
import { getServerLocale } from '@/i18n/server';
import { translate } from '@/i18n/translate';
import { getOpenInvitation } from '@/lib/invitations';
import { InviteSetPassword } from './InviteSetPassword';

const InviteInvalid = async () => {
	const locale = await getServerLocale();
	return (
		<div className="flex h-full w-full items-center justify-center bg-white p-6 dark:bg-zinc-950">
			<div className="absolute right-4 top-4">
				<LanguageSwitcher />
			</div>
			<div className="flex max-w-sm flex-col items-center gap-4 text-center">
				<ProductBrand variant="lockup" />
				<p className="text-sm text-body dark:text-zinc-300">
					{translate(locale, 'This invitation is invalid or has expired.')}
				</p>
			</div>
		</div>
	);
};

const InvitePage = async ({ params }: { params: Promise<{ token: string }> }) => {
	const { token } = await params;
	const invitation = await getOpenInvitation(token);
	if (!invitation) return <InviteInvalid />;
	return <InviteSetPassword token={token} email={invitation.email} kind={invitation.kind} />;
};

export default InvitePage;
