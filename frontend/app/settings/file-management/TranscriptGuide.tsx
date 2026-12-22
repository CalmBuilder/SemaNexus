// SPDX-License-Identifier: Apache-2.0

import { useI18n } from '@/i18n';

export const MAX_FILES = 10;

export function TranscriptGuide() {
	const { t, locale } = useI18n();
	const sample = {
		messages: [
			{
				role: 'user',
				content: locale === 'zh-CN' ? '订单在哪里查看？' : 'Where can I find my orders?',
			},
			{
				role: 'assistant',
				content:
					locale === 'zh-CN'
						? '打开个人中心，选择“我的订单”。'
						: 'Open your profile and select My Orders.',
			},
		],
	};
	return (
		<div className="max-w-md space-y-2 text-center text-sm text-body">
			<p>{t('Upload a JSON conversation to search its messages later.')}</p>
			<p>
				{t(
					'Each message needs a role and content. Up to {count} files at a time, 10 MiB each.',
					{ count: MAX_FILES },
				)}
			</p>
			<a
				className="inline-block text-link underline underline-offset-4 hover:text-link-hover"
				download="conversation-example.json"
				href={`data:application/json;charset=utf-8,${encodeURIComponent(JSON.stringify(sample, null, 2))}`}
			>
				{t('Download sample conversation (.json)')}
			</a>
		</div>
	);
}
