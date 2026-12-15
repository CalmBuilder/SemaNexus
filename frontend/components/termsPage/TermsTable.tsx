// SPDX-License-Identifier: Apache-2.0

'use client';

import { Translated, useI18n } from '@/i18n';

import Link from 'next/link';

import { CertificationBadge } from '@/common/CertificationBadge';
import { TextInput } from '@/common/Input';
import { OwnerLabel } from '@/common/OwnerLabel';
import { OwnersSelect } from '@/common/OwnersSelect';
import { TagOverflow } from '@/common/TagOverflow';
import {
	LinkRow,
	TABLE_CELL,
	TABLE_FRAME,
	TABLE_HEADER_CELL,
} from '@/components/dataPage/CatalogListParts';
import { findOwner, ownerChoices } from '@/lib/owners';
import { OwnerPermission, type Owner } from '@/types/owners';
import type { Term } from '@/types/terms';
import type { TermAttributeCounts, TermsEditing } from '@/types/termsListing';

type TermsTableProps = {
	terms: Term[];
	owners: Owner[];
	counts: TermAttributeCounts;
	/** Set in edit mode: rows stop opening the term, and the owner becomes a dropdown for terms the account may edit. */
	edit?: TermsEditing;
};

const termPath = (term: Term): string => `/terms?focus=${encodeURIComponent(term.id)}`;

const EditableName = ({ term, edit }: { term: Term; edit: TermsEditing }) => {
	const { t } = useI18n();
	if (!edit.canEdit(term)) return <span>{term.name}</span>;
	return (
		<TextInput
			value={edit.drafts[term.id]?.name ?? term.name}
			readOnly={edit.disabled}
			onChange={(event) => edit.onChange(term, { name: event.target.value })}
			aria-label={t('Name of {name}', { name: term.name })}
		/>
	);
};

/**
 * "Glossary Table View" (Terms): the Data tables' list, cell for cell — 32px headers with a
 * divider, 36px rows, a row that opens its term wherever it is clicked. Tags take what the other
 * columns leave and give way with "…". The design's Usage column is left out: the terms list does
 * not carry usage.
 */
export const TermsTable = ({ terms, owners, counts, edit }: TermsTableProps) => (
	<div className={TABLE_FRAME}>
		<table className="w-full border-collapse text-sm">
			<thead>
				<tr>
					<th className={TABLE_HEADER_CELL}>
						<Translated text="Term Name" />
					</th>
					<th className={`${TABLE_HEADER_CELL} w-px`}>
						<Translated text="Owner" />
					</th>
					<th className={`${TABLE_HEADER_CELL} w-px text-center`}>
						<Translated text="Certification" />
					</th>
					<th className={`${TABLE_HEADER_CELL} w-px text-center`}>
						<Translated text="Column Attributes" />
					</th>
					<th className={`${TABLE_HEADER_CELL} w-px text-center`}>
						<Translated text="SQL Attributes" />
					</th>
					<th className={`${TABLE_HEADER_CELL} w-px text-center`}>
						<Translated text="Related Terms" />
					</th>
					<th className={`${TABLE_HEADER_CELL} w-80`}>
						<Translated text="Tags" />
					</th>
				</tr>
			</thead>
			<tbody>
				{terms.map((term) => (
					<LinkRow key={term.id} href={termPath(term)} disabled={edit != null}>
						<td className={`${TABLE_CELL} max-w-0 truncate`}>
							{edit != null ? (
								<EditableName term={term} edit={edit} />
							) : (
								<Link href={termPath(term)}>{term.name}</Link>
							)}
						</td>
						<td className={`${TABLE_CELL} whitespace-nowrap`}>
							{edit?.canEdit(term) ? (
								<OwnersSelect
									owners={ownerChoices(
										owners,
										OwnerPermission.catalog,
										term.owner_id,
									)}
									value={
										(edit.drafts[term.id]?.owner_id !== undefined
											? edit.drafts[term.id]?.owner_id
											: term.owner_id) ?? ''
									}
									onChange={(next) =>
										edit.onChange(term, { owner_id: next === '' ? null : next })
									}
									disabled={edit.disabled}
									variant="cell"
								/>
							) : (
								<OwnerLabel owner={findOwner(owners, term.owner_id)} inheritColor />
							)}
						</td>
						<td className={TABLE_CELL}>
							<div className="flex items-center justify-center">
								<CertificationBadge
									status={term.certification}
									iconOnly
									decorative
								/>
							</div>
						</td>
						<td className={`${TABLE_CELL} text-center`}>
							{counts.columnAttributes.get(term.id) ?? 0}
						</td>
						<td className={`${TABLE_CELL} text-center`}>
							{counts.sqlAttributes.get(term.id) ?? 0}
						</td>
						<td className={`${TABLE_CELL} text-center`}>
							{counts.related.get(term.id) ?? 0}
						</td>
						<td className={`${TABLE_CELL} max-w-0 whitespace-nowrap`}>
							<TagOverflow tags={(term.tags ?? []).map((tag) => tag.name)} />
						</td>
					</LinkRow>
				))}
			</tbody>
		</table>
	</div>
);
