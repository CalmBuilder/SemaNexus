// SPDX-License-Identifier: Apache-2.0
'use client';

import { useState } from 'react';
import { termsApi } from '@/api/terms';
import { useSession } from '@/auth/auth-client';
import { canEditEntity } from '@/lib/owners';
import { useQuery } from '@tanstack/react-query';
import { loadReviewColumns } from './reviewColumns';
import { useI18n } from '@/i18n';
import type { ColumnAttribute } from '@/types/terms';

type ReviewProps = { attribute: ColumnAttribute; termId: string; onAdopted: () => void };
export const SemanticReview = (props: ReviewProps) => {
	const { t } = useI18n();
	const [open, setOpen] = useState(false);
	return (
		<section className="rounded-lg border border-zinc-200 bg-surface-default text-sm text-body dark:border-zinc-700">
			<button
				type="button"
				aria-expanded={open}
				onClick={() => setOpen(!open)}
				className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left font-semibold text-heading"
			>
				{t('Compare definitions')}
				<span aria-hidden="true" className="text-brand dark:text-brand-light">
					{open ? '−' : '+'}
				</span>
			</button>
			{open && <ReviewContent {...props} />}
		</section>
	);
};

const ReviewContent = ({ attribute, termId, onAdopted }: ReviewProps) => {
	const { t } = useI18n();
	const query = useQuery({
		queryKey: ['column-definition-review', termId, attribute.id, attribute.modified],
		queryFn: ({ signal }) => loadReviewColumns(attribute, termId, signal),
		retry: false,
		gcTime: 0,
		refetchOnMount: 'always',
	});
	const status =
		attribute.review_status === 'untracked'
			? t('No historical binding record')
			: attribute.review_status === 'incompatible'
				? t('Source schema changed')
				: attribute.certified
					? t('Certified')
					: t('Pending Approval');
	return (
		<div className="space-y-3 border-t border-zinc-200 px-4 py-3 dark:border-zinc-700">
			<p className="text-secondary">
				{t(
					'Certification applies to each definition separately. Check units and conditions before using them together.',
				)}
			</p>
			<div className="rounded-md bg-zinc-50 p-3 dark:bg-zinc-900">
				<div className="mb-1 font-medium">
					{t('Attribute description')} · {status}
				</div>
				<p className="whitespace-pre-wrap break-words">
					{attribute.description?.trim()
						? attribute.description
						: t('No attribute description')}
				</p>
			</div>
			{query.isFetching ? (
				<p role="status">{t('Loading column definitions…')}</p>
			) : query.isError || !query.data ? (
				<div role="alert">
					{t(
						'Could not verify all linked columns. Refresh this page if the links have changed.',
					)}{' '}
					<button
						type="button"
						className="text-brand underline dark:text-brand-light"
						onClick={() => void query.refetch()}
					>
						{t('Retry')}
					</button>
				</div>
			) : query.data.length === 0 ? (
				<p>{t('No linked columns found.')}</p>
			) : (
				<ul className="max-h-96 divide-y divide-zinc-200 overflow-y-auto dark:divide-zinc-700">
					{query.data.map((c) => (
						<li key={c.id} className="space-y-1 py-3">
							<div className="flex flex-wrap items-center gap-2">
								{c.relationship_types.map((kind) => (
									<span
										key={kind}
										className="rounded bg-brand/10 px-2 py-0.5 text-xs font-medium text-brand dark:text-brand-light"
									>
										{kind === 'HAS_ATTRIBUTE'
											? t('Direct column')
											: t('Referencing column')}
									</span>
								))}
								<code className="break-all">
									{[c.database_name, c.schema_name, c.table_name, c.name].join(
										'.',
									)}
								</code>
								<span className="text-secondary">{c.data_type}</span>
							</div>
							<div className="text-secondary">
								{t('Catalog column description')} ·{' '}
								{c.description_certified == null
									? t('Certification unknown')
									: c.description_certified
										? t('Certified')
										: t('Pending Approval')}
							</div>
							<p className="whitespace-pre-wrap break-words">
								{c.description?.trim()
									? c.description
									: t('No description on the column itself.')}
							</p>
							{c.draft && (
								<DraftReview
									attribute={attribute}
									termId={termId}
									onAdopted={onAdopted}
									draft={c.draft}
								/>
							)}
						</li>
					))}
				</ul>
			)}
		</div>
	);
};

const DraftReview = ({
	attribute,
	termId,
	onAdopted,
	draft,
}: ReviewProps & { draft: { description: string; revision: string } }) => {
	const { t } = useI18n();
	const { data: session } = useSession();
	const canAdopt = canEditEntity({
		user: session?.user ? { id: session.user.id, role: session.user.role ?? null } : null,
		permission: { catalog: ['edit'] },
	});
	const [state, setState] = useState<'idle' | 'saving' | 'failed' | 'saved'>('idle');
	const adopt = async () => {
		setState('saving');
		try {
			const result = await termsApi.updateColumnAttribute(termId, attribute.id, {
				adopt_draft: draft.revision,
			});
			if (result.error || result.data.description !== draft.description) {
				setState('failed');
				return;
			}
			setState('saved');
			onAdopted();
		} catch {
			setState('failed');
		}
	};
	return (
		<div className="mt-3 space-y-2 rounded-md border border-zinc-200 p-3 dark:border-zinc-700">
			<p className="font-medium">{t('Generated draft · Not in use')}</p>
			<p className="whitespace-pre-wrap break-words">{draft.description}</p>
			<p className="text-secondary">
				{t(
					'Check every condition against the column. Adoption updates the attribute only and does not certify it.',
				)}
			</p>
			{state === 'failed' ? (
				<p role="alert">
					{t('Could not confirm adoption. Refresh and review the latest definitions.')}
				</p>
			) : (
				canAdopt && (
					<button
						type="button"
						className="font-semibold text-brand hover:underline dark:text-brand-light"
						disabled={state !== 'idle'}
						onClick={adopt}
					>
						{t('Confirm and adopt description')}
					</button>
				)
			)}
		</div>
	);
};
