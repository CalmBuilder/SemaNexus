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
				headers: expect.objectContaining({ 'x-semanexus-user-id': 'authenticated-user' }),
			}),
		);
		const init = fetchBackend.mock.calls[0][1];
		expect(new TextDecoder().decode(init.body)).toBe('data_layer: {}');
		expect(response.status).toBe(503);
		expect(response.headers.get('retry-after')).toBe('5');
		expect(response.headers.get('cache-control')).toBe('private, no-store');
		expect(await response.json()).toEqual({
			detail: 'Another model import is still in progress',
		});
	});

	it('forwards uploaded bytes without corrupting them', async () => {
		const fetchBackend = vi.fn().mockResolvedValue(new Response('{}'));
		vi.stubGlobal('fetch', fetchBackend);
		const bytes = new Uint8Array([0x00, 0x80, 0xff, 0x61, 0x0a]);
		const request = new Request('http://localhost:3000/api/documents', {
			method: 'POST',
			headers: { 'content-type': 'multipart/form-data; boundary=synthetic' },
			body: bytes,
		});

		await proxyToBackend(request, { userId: 'authenticated-user' });

		const init = fetchBackend.mock.calls[0][1];
		expect([...new Uint8Array(init.body)]).toEqual([...bytes]);
		expect(init.headers['Content-Type']).toBe('multipart/form-data; boundary=synthetic');
		expect(init.headers['x-semanexus-user-id']).toBe('authenticated-user');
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

const upload = (body: ReadableStream<Uint8Array>): Request =>
	new Request('http://app.test/api/documents?replace=true', {
		method: 'POST',
		headers: { 'Content-Type': 'multipart/form-data; boundary=x' },
		body,
		duplex: 'half',
	} as RequestInit);

describe('proxyToBackend with streamBody', () => {
	it('sends the first bytes on before the last have arrived', async () => {
		let source!: ReadableStreamDefaultController<Uint8Array>;
		const body = new ReadableStream<Uint8Array>({
			start: (controller) => {
				source = controller;
			},
		});
		const received: number[] = [];
		vi.stubGlobal('fetch', async (target: string, init: RequestInit) => {
			expect(new URL(target).pathname + new URL(target).search).toBe(
				'/api/documents?replace=true',
			);
			expect(new Headers(init.headers).get('content-type')).toContain('boundary=x');
			const reader = (init.body as ReadableStream<Uint8Array>).getReader();
			received.push((await reader.read()).value?.length ?? 0);
			// Only now does the client send the rest: a buffering proxy would never get here.
			source.enqueue(new Uint8Array(2));
			source.close();
			received.push((await reader.read()).value?.length ?? 0);
			return Response.json({ data: {} }, { status: 202 });
		});

		const answer = proxyToBackend(upload(body), { userId: 'u', streamBody: true });
		source.enqueue(new Uint8Array(3));

		expect((await answer).status).toBe(202);
		expect(received).toEqual([3, 2]);
	});

	it('answers with a reason when the connection breaks', async () => {
		vi.stubGlobal('fetch', () => Promise.reject(new TypeError('fetch failed')));
		const answer = await proxyToBackend(upload(new Blob(['x']).stream()), {
			streamBody: true,
		});
		expect(answer.status).toBe(502);
		expect((await answer.json()).detail).toContain('connection was lost');
	});
});
