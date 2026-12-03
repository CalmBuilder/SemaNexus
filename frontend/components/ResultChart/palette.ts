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

/** Default color assignment order when a series omits an explicit color. */
export const CYCLE: ChartColor[] = ['blue', 'green', 'amber', 'red', 'neutral'];

/** Diverging colors for delta charts; gain/loss is also encoded by bar direction. */
export const GAIN = PALETTE.green;
export const LOSS = PALETTE.red;

/** Resolve the color for series `index`, honoring its explicit color or cycling. */
export function seriesColor(color: ChartColor | undefined, index: number): string {
	return PALETTE[color ?? CYCLE[index % CYCLE.length]];
}
