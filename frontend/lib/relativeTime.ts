// All rights reserved.
// SPDX-License-Identifier: Apache-2.0

const UNITS: [limit: number, seconds: number, unit: Intl.RelativeTimeFormatUnit][] = [
	[60, 1, 'second'],
	[3600, 60, 'minute'],
	[86400, 3600, 'hour'],
	[604800, 86400, 'day'],
	[2592000, 604800, 'week'],
	[31536000, 2592000, 'month'],
];

/**
 * How long ago a moment was, as a card says it: "23 hours ago", "1 week ago", "2 years ago".
 * "Never" when there is no moment, which is what an object nobody has edited shows.
 */
export const timeAgo = (
	iso: string | null | undefined,
	now: Date = new Date(),
	locale: 'en' | 'zh-CN' = 'en',
): string => {
	const missing = locale === 'zh-CN' ? '从未' : 'Never';
	if (iso == null || iso === '') return missing;
	const then = new Date(iso).getTime();
	if (Number.isNaN(then)) return missing;
	const elapsed = Math.max(0, Math.floor((now.getTime() - then) / 1000));
	if (elapsed < 60) return locale === 'zh-CN' ? '刚刚' : 'Just now';
	const format = new Intl.RelativeTimeFormat(locale);
	for (const [limit, seconds, unit] of UNITS) {
		if (elapsed < limit) {
			const count = Math.floor(elapsed / seconds);
			return format.format(-count, unit);
		}
	}
	const years = Math.floor(elapsed / 31536000);
	return format.format(-years, 'year');
};
