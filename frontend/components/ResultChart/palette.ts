// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : palette.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import type { ChartColor } from './types';

/** Named series colors, including an independent green for positive values. */
export const PALETTE: Record<ChartColor, string> = {
	green: 'var(--result-chart-positive)',
	blue: 'var(--result-chart-brand)',
	amber: '#e8b500',
	red: '#e5484d',
	neutral: 'var(--result-chart-neutral, #8c8c95)',
};

/**
 * Series colors, in order. The first four are the named colors; the rest are SemaNexus Objects
 * colors, so a chart with many series (one line per salesperson) never repeats a color until
 * it has used ten.
 */
export const CYCLE: string[] = [
	PALETTE.green,
	PALETTE.blue,
	PALETTE.amber,
	PALETTE.red,
	'var(--color-obj-dashboard)',
	'var(--color-obj-column)',
	'var(--color-obj-tag)',
	'var(--color-obj-table)',
	'var(--color-obj-site)',
	PALETTE.neutral,
];

/** Diverging colors for delta charts; gain/loss is also encoded by bar direction. */
export const GAIN = PALETTE.green;
export const LOSS = PALETTE.red;

/**
 * The color for series `index`. Always from the SemaNexus list, in order: the agent's own color
 * choice is ignored, so two series never share a color and nothing falls outside the theme.
 */
export function seriesColor(_color: ChartColor | undefined, index: number): string {
	return CYCLE[index % CYCLE.length];
}
