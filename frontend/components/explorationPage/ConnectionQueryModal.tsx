// SPDX-License-Identifier: Apache-2.0

'use client';

import { useState } from 'react';
import Link from 'next/link';
import { Button } from '@/common/Button';
import { Icon, IconName } from '@/common/icons';
import { SqlBlock } from '@/common/SqlBlock';
import { Modal } from '@/common/modal/Modal';
import { ButtonTheme, Size } from '@/enums/button';
import { catalogPathFromFocusId } from '@/lib/data/data-catalog-path';
import { useI18n } from '@/i18n';
import type { ExplorationDataNode, ExplorationLink } from '@/types/exploration';

export const ConnectionQueryModal = ({
	link,
	tables,
	onClose,
}: {
	link: ExplorationLink;
	tables: ExplorationDataNode[];
	onClose: () => void;
}) => {
	const { t } = useI18n();
	const [index, setIndex] = useState(0);
	const queries = link.queries ?? [];
	return (
		<Modal open onClose={onClose} dismissible className="w-full max-w-3xl">
			<header className="flex items-center justify-between border-b border-zinc-200 px-5 py-3 dark:border-zinc-700">
				<h2 className="font-semibold">{t('Connection Query')}</h2>
				<div className="flex items-center gap-2">
					{queries.length > 1 && (
						<>
							<Button
								type="button"
								theme={ButtonTheme.IconNeutral}
								size={Size.SMALL}
								iconOnly
								disabled={index === 0}
								onClick={() => setIndex(index - 1)}
								aria-label={t('Previous query')}
							>
								<Icon name={IconName.ChevronRight} className="h-6 w-6 rotate-180" />
							</Button>
							<span>
								{index + 1}/{queries.length}
							</span>
							<Button
								type="button"
								theme={ButtonTheme.IconNeutral}
								size={Size.SMALL}
								iconOnly
								disabled={index >= queries.length - 1}
								onClick={() => setIndex(index + 1)}
								aria-label={t('Next query')}
							>
								<Icon name={IconName.ChevronRight} className="h-6 w-6" />
							</Button>
						</>
					)}
					<Button
						type="button"
						theme={ButtonTheme.IconNeutral}
						size={Size.SMALL}
						iconOnly
						onClick={onClose}
						aria-label={t('Close query')}
					>
						<Icon name={IconName.Close} className="h-6 w-6" />
					</Button>
				</div>
			</header>
			<div className="flex max-h-[70dvh] flex-col gap-4 overflow-y-auto p-5">
				{queries[index] && <SqlBlock sql={queries[index]} label={t('SQL Code')} />}
				{link.foreignKeys && link.foreignKeys.length > 0 && (
					<section>
						<h3 className="mb-2 font-semibold">{t('Foreign Keys')}</h3>
						{link.foreignKeys.map((key) => (
							<p key={`${key.sourceColumn}:${key.targetColumn}`} className="text-sm">
								{key.sourceColumn} → {key.targetColumn}
							</p>
						))}
					</section>
				)}
				<section>
					<h3 className="mb-2 font-semibold">
						{t('Data Objects')} ({tables.length})
					</h3>
					{tables.map((table) => (
						<p key={table.id} className="py-1 text-sm">
							<Link
								className="text-brand underline dark:text-brand-light"
								href={catalogPathFromFocusId(
									`${table.databaseId}|${table.schemaId}|${table.id}`,
								)}
							>
								{table.name}
							</Link>
						</p>
					))}
				</section>
			</div>
		</Modal>
	);
};
