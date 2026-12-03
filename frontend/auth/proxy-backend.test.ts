// SPDX-License-Identifier: Apache-2.0
import { afterEach, describe, expect, it, vi } from 'vitest';
import { proxyToBackend } from './proxy-backend';

describe('backend proxy', () => {
	afterEach(() => vi.unstubAllGlobals());

	it('forwards the authenticated identity and preserves retry guidance', async () => {
		const fetchBackend = vi.fn().mockResolvedValue(
			new Response(JSON.stringify({ detail: 'Another model import is still in progress' }), {
				status: 503,
				headers: { 'content-type': 'application/json', 'retry-after': '5' },
			}),
		);
		vi.stubGlobal('fetch', fetchBackend);
		const request = new Request('http://localhost:3000/api/model/import?replace=true', {
			method: 'POST',
			headers: { 'content-type': 'application/yaml', 'x-semanexus-user-id': 'untrusted' },
			body: 'data_layer: {}',
		});

		const response = await proxyToBackend(request, { userId: 'authenticated-user' });

		expect(fetchBackend).toHaveBeenCalledWith(
			expect.stringContaining('/api/model/import?replace=true'),
			expect.objectContaining({
				method: 'POST',
				body: 'data_layer: {}',
				headers: expect.objectContaining({ 'x-semanexus-user-id': 'authenticated-user' }),
			}),
		);
		expect(response.status).toBe(503);
		expect(response.headers.get('retry-after')).toBe('5');
		expect(response.headers.get('cache-control')).toBe('private, no-store');
		expect(await response.json()).toEqual({
			detail: 'Another model import is still in progress',
		});
	});

	it('preserves structured model conflicts and their status', async () => {
		const detail = { code: 'model_import_conflict', conflicts: [{ kind: 'ambiguous_id' }] };
		vi.stubGlobal(
			'fetch',
			vi.fn().mockResolvedValue(
				new Response(JSON.stringify({ detail }), {
					status: 409,
					headers: { 'content-type': 'application/json' },
				}),
			),
		);

		const response = await proxyToBackend(
			new Request('http://localhost:3000/api/model/import'),
		);

		expect(response.status).toBe(409);
		expect(await response.json()).toEqual({ detail });
	});
});
