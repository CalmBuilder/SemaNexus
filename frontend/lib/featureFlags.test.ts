// SPDX-License-Identifier: Apache-2.0

import { afterEach, describe, expect, it, vi } from 'vitest';
import { readFlag } from './featureFlags';

afterEach(() => vi.unstubAllEnvs());

describe('feature flag compatibility', () => {
	it('preserves the previous semantic foreign key setting', () => {
		vi.stubEnv('PREVENT_SEMANTIC_FK_DB_QUERIES', 'true');
		vi.stubEnv('SEMANTIC_FK_VALIDATION_ENABLED', '');
		expect(readFlag('semantic_fk_validation_enabled', null)).toBe(false);
	});

	it('preserves the previous table SQL attribute setting', () => {
		vi.stubEnv('ENABLE_TABLE_SQL_ATTRIBUTES', 'true');
		vi.stubEnv('TABLE_SQL_ATTRIBUTES_ENABLED', '');
		expect(readFlag('table_sql_attributes_enabled', null)).toBe(true);
	});

	it('lets the new environment setting override the previous setting', () => {
		vi.stubEnv('PREVENT_SEMANTIC_FK_DB_QUERIES', 'true');
		vi.stubEnv('SEMANTIC_FK_VALIDATION_ENABLED', 'true');
		expect(readFlag('semantic_fk_validation_enabled', null)).toBe(true);
	});

	it('lets a saved setting override both environment settings', () => {
		vi.stubEnv('PREVENT_SEMANTIC_FK_DB_QUERIES', 'true');
		vi.stubEnv('SEMANTIC_FK_VALIDATION_ENABLED', 'false');
		expect(readFlag('semantic_fk_validation_enabled', 'true')).toBe(true);
	});
});
