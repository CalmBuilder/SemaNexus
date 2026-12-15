// SPDX-License-Identifier: Apache-2.0

export type CertificationRow = { id: string; certified: boolean };

/** Apply one row at a time so a partial failure is reported honestly. */
export async function applyBulkCertification(
	rows: CertificationRow[],
	certified: boolean,
	onChange: (id: string, value: boolean) => void | boolean | Promise<void | boolean>,
): Promise<{ updated: number; failed: number }> {
	let updated = 0;
	let failed = 0;
	const seen = new Set<string>();
	for (const row of rows) {
		if (row.certified === certified || seen.has(row.id)) continue;
		seen.add(row.id);
		try {
			if ((await onChange(row.id, certified)) === false) failed += 1;
			else updated += 1;
		} catch {
			failed += 1;
		}
	}
	return { updated, failed };
}
