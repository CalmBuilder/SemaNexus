// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : OauthStatus.tsx
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

export const OauthStatus = ({ title, children }: { title: string; children: React.ReactNode }) => (
	<div className="flex w-full max-w-md flex-col gap-3 text-center">
		<h1 className="text-xl font-semibold text-heading">{title}</h1>
		<p className="text-sm text-body dark:text-secondary">{children}</p>
	</div>
);
