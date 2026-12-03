// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from 'vitest';
import { API_TOKEN_PREFIX, isApiToken } from './token-prefix';

describe('API token prefixes', () => {
	it('accepts only the SemaNexus prefix', () => {
		expect(API_TOKEN_PREFIX).toBe('semanexus_');
		expect(isApiToken('semanexus_example')).toBe(true);
		expect(isApiToken('unrelated')).toBe(false);
	});
});
