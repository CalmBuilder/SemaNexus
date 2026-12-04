// SPDX-License-Identifier: Apache-2.0

import { runInNewContext } from 'node:vm';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { resolveTheme, THEME_INIT_SCRIPT } from './theme';

afterEach(() => vi.unstubAllGlobals());

describe('theme compatibility', () => {
	it('uses a light theme when the browser has no matchMedia support', () => {
		vi.stubGlobal('window', {});
		expect(resolveTheme('device')).toBe('light');
	});

	it('applies the saved preference even when localStorage is unavailable', () => {
		const root = { setAttribute: vi.fn(), style: { colorScheme: '' } };
		runInNewContext(THEME_INIT_SCRIPT, {
			window: {},
			document: { documentElement: root },
			get localStorage() {
				throw new Error('blocked');
			},
		});
		expect(root.setAttribute).toHaveBeenCalledWith('data-theme', 'light');
		expect(root.style.colorScheme).toBe('light');
	});

	it('respects dark mode saved before the page loads', () => {
		const root = { setAttribute: vi.fn(), style: { colorScheme: '' } };
		runInNewContext(THEME_INIT_SCRIPT, {
			window: {},
			localStorage: { getItem: () => 'dark' },
			document: { documentElement: root },
		});
		expect(root.setAttribute).toHaveBeenCalledWith('data-theme', 'dark');
		expect(root.style.colorScheme).toBe('dark');
	});
});
