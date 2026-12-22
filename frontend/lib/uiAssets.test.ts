// SPDX-License-Identifier: Apache-2.0
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { expect, it } from 'vitest';

const root = fileURLToPath(new URL('../', import.meta.url));

it('ships local images referenced by UI components and styles', () => {
	const missing: string[] = [];
	for (const dir of ['app', 'common', 'components']) {
		const base = join(root, dir);
		for (const file of readdirSync(base, { recursive: true, encoding: 'utf8' })) {
			if (!/\.(tsx?|css)$/.test(file)) continue;
			const source = readFileSync(join(base, file), 'utf8');
			const paths = source.matchAll(
				/["'`(](\/[\w./-]+\.(?:svg|webp|png|gif|jpe?g|avif))(?=["'`)?#])/gi,
			);
			for (const [, path] of paths) {
				if (!existsSync(join(root, 'public', path)))
					missing.push(`${dir}/${file}: ${path}`);
			}
		}
	}
	expect(missing).toEqual([]);
});

it('ships both themes for dynamically selected certification icons', () => {
	for (const status of ['pending', 'certified', 'partial', 'error']) {
		for (const theme of ['', '-dark']) {
			expect(existsSync(join(root, 'public/certification', status + theme + '.svg'))).toBe(
				true,
			);
		}
	}
});

it('links settings and account menus to existing pages', () => {
	for (const file of [
		'components/settings/SettingsNav.tsx',
		'common/UserMenu.tsx',
		'app/admin/layout.tsx',
	]) {
		const source = readFileSync(join(root, file), 'utf8');
		const paths = Array.from(
			source.matchAll(/['"](\/(?:settings|account|admin)\/[\w/-]+)['"]/g),
			(match) => match[1],
		);
		expect(paths.length).toBeGreaterThan(0);
		for (const path of paths) {
			expect(existsSync(join(root, 'app', path, 'page.tsx')), path).toBe(true);
		}
	}
});
