// SPDX-License-Identifier: Apache-2.0
import { afterEach, describe, expect, it, vi } from 'vitest';
import { isMcpClientCallback } from './oauth-loopback';

describe('loopback OAuth redirects', () => {
	afterEach(() => vi.unstubAllEnvs());
	it('keeps a consent page on the same loopback port inside the app', () => {
		vi.stubEnv('APP_URL', 'http://127.0.0.1:49591');
		expect(
			isMcpClientCallback(
				new URL('http://localhost:49591/oauth/consent'),
				'http://127.0.0.1:49591/api/auth',
			),
		).toBe(false);
		expect(
			isMcpClientCallback(
				new URL('http://localhost:41967/callback'),
				'http://127.0.0.1:49591/api/auth',
			),
		).toBe(true);
	});
});
