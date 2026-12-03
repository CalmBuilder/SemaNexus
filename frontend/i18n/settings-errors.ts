// @Time    : 2026/12/02 11:44
// @Author  : zhanglp8181
// @File    : settings-errors.ts
// @Software: PyCharm
// SPDX-License-Identifier: Apache-2.0

import type { TranslationParams } from './translate';

type Translator = (key: string, params?: TranslationParams) => string;

const patterns: ReadonlyArray<{
	pattern: RegExp;
	key: string;
	parameters: readonly string[];
}> = [
	{
		pattern: /^Discovery request failed \(HTTP (\d+)\)\.$/,
		key: 'Discovery request failed (HTTP {status}).',
		parameters: ['status'],
	},
	{
		pattern: /^Discovery document is missing "([^"]+)"\.$/,
		key: 'Discovery document is missing "{field}".',
		parameters: ['field'],
	},
	...(['Zone', 'Tag', 'Group', 'Rule'] as const).map((type) => ({
		pattern: new RegExp(`^${type} with name (.+) already exists$`),
		key: `${type} with name {name} already exists`,
		parameters: ['name'],
	})),
	...(['Zone', 'Tag', 'Group', 'Rule'] as const).map((type) => ({
		pattern: new RegExp(`^${type} (.+) not found$`),
		key: `${type} {id} not found`,
		parameters: ['id'],
	})),
	...(['Group', 'Tag'] as const).map((type) => ({
		pattern: new RegExp(`^${type} name must be at most (\\d+) characters$`),
		key: `${type} name must be at most {count} characters`,
		parameters: ['count'],
	})),
	{
		pattern: /^Unknown user id\(s\): (.+)$/,
		key: 'Unknown user id(s): {ids}',
		parameters: ['ids'],
	},
	{
		pattern: /^Timeout must be a whole number of seconds from (\d+) to (\d+)\.$/,
		key: 'Timeout must be a whole number of seconds from {min} to {max}.',
		parameters: ['min', 'max'],
	},
	{
		pattern: /^Request failed with status code (\d+)$/,
		key: 'Request failed with status code {status}',
		parameters: ['status'],
	},
];

/** Localize known API errors while leaving unrecognized details intact. */
export const translateSettingsError = (message: string, t: Translator): string => {
	for (const { pattern, key, parameters } of patterns) {
		const match = pattern.exec(message);
		if (match) {
			const values = Object.fromEntries(
				parameters.map((name, index) => [name, match[index + 1]]),
			);
			return t(key, values);
		}
	}
	return t(message);
};
