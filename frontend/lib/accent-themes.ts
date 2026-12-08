// SPDX-License-Identifier: Apache-2.0

import type { AccentTheme } from '@/types/theme';

export const DEFAULT_ACCENT: AccentTheme = 'default';

/**
 * The themes in the order the design lays them out. The colours themselves live
 * in globals.css under `[data-accent='<id>']`, so a card can preview its own.
 */
export const ACCENT_THEMES: readonly { id: AccentTheme; label: string }[] = [
	{ id: 'default', label: 'Default blue' },
	{ id: 'sushi', label: 'Teal' },
	{ id: 'lagoon', label: 'Aqua' },
	{ id: 'waterfall', label: 'Sky blue' },
	{ id: 'lime', label: 'Green' },
	{ id: 'grass', label: 'Forest green' },
	{ id: 'purple', label: 'Purple' },
	{ id: 'lollipop', label: 'Pink' },
	{ id: 'flamingo', label: 'Rose' },
	{ id: 'orange', label: 'Orange' },
	{ id: 'yellow', label: 'Yellow' },
	{ id: 'black', label: 'Monochrome' },
];

export const isAccentTheme = (v: string | null): v is AccentTheme =>
	ACCENT_THEMES.some((t) => t.id === v);
