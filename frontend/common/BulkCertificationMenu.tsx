// SPDX-License-Identifier: Apache-2.0

'use client';

import { useState } from 'react';
import { Popover } from '@/common/Popover';
import { Toast } from '@/common/Toast';
import { ToastVariant } from '@/enums/toast';
import { useI18n } from '@/i18n';
import { applyBulkCertification, type CertificationRow } from './bulkCertification';

export const BulkCertificationMenu = ({
	rows,
	onChange,
}: {
	rows: CertificationRow[];
	onChange: (id: string, certified: boolean) => void | boolean | Promise<void | boolean>;
}) => {
	const { t } = useI18n();
	const [saving, setSaving] = useState(false);
	const [result, setResult] = useState<{ message: string; failed: boolean } | null>(null);
	const apply = async (certified: boolean) => {
		if (saving) return;
		setSaving(true);
		setResult(null);
		try {
			const outcome = await applyBulkCertification(rows, certified, onChange);
			setResult({
				message: t('Bulk certification: {updated} updated, {failed} failed.', outcome),
				failed: outcome.failed > 0,
			});
		} finally {
			setSaving(false);
		}
	};
	return (
		<>
			<Toast
				open={result != null}
				message={result?.message ?? ''}
				variant={result?.failed ? ToastVariant.Error : ToastVariant.Success}
				onClose={() => setResult(null)}
			/>
			<Popover
				menu
				panelClassName="min-w-44 py-1"
				trigger={({ open, toggle }) => (
					<button
						type="button"
						aria-label={t('Bulk certification')}
						aria-expanded={open}
						aria-disabled={saving}
						onClick={(event) => {
							if (!saving) toggle(event);
						}}
						className="ml-2 rounded px-1 text-link hover:bg-action-light-hover"
					>
						{saving ? t('Saving…') : t('Bulk edit')}
					</button>
				)}
			>
				{({ close }) => (
					<div role="menu">
						{[
							{ value: true, label: 'Certify eligible rows' },
							{ value: false, label: 'Mark eligible rows pending' },
						].map(({ value, label }) => (
							<button
								key={label}
								type="button"
								role="menuitem"
								onClick={() => {
									close();
									void apply(value);
								}}
								className="block w-full px-3 py-2 text-left text-sm hover:bg-action-light-hover"
							>
								{t(label)}
							</button>
						))}
					</div>
				)}
			</Popover>
		</>
	);
};
