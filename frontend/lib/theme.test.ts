// SPDX-License-Identifier: Apache-2.0

import { runInNewContext } from 'node:vm';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ACCENT_STORAGE_KEY, resolveTheme, THEME_INIT_SCRIPT, THEME_STORAGE_KEY } from './theme';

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

	it('restores a valid accent before rendering', () => {
		const root = { setAttribute: vi.fn(), style: { colorScheme: '' } };
		runInNewContext(THEME_INIT_SCRIPT, {
			window: {},
			localStorage: {
				getItem: (key: string) =>
					key === THEME_STORAGE_KEY
						? 'dark'
						: key === ACCENT_STORAGE_KEY
							? 'purple'
							: null,
			},
			document: { documentElement: root },
		});
		expect(root.setAttribute).toHaveBeenCalledWith('data-theme', 'dark');
		expect(root.setAttribute).toHaveBeenCalledWith('data-accent', 'purple');
	});

	it('keeps the default accent when the stored value is unknown', () => {
		const root = { setAttribute: vi.fn(), style: { colorScheme: '' } };
		runInNewContext(THEME_INIT_SCRIPT, {
			window: {},
			localStorage: {
				getItem: (key: string) => (key === ACCENT_STORAGE_KEY ? 'unknown' : null),
			},
			document: { documentElement: root },
		});
		expect(root.setAttribute).not.toHaveBeenCalledWith('data-accent', expect.anything());
	});
});
