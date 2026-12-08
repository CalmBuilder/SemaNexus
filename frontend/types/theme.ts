// SPDX-License-Identifier: Apache-2.0

/** The colour scheme preference. `device` follows the OS. */
export type ThemeMode = 'light' | 'dark' | 'device';

/** The icons the user menu paints from `public/user-menu/`. */
export type MenuIconName = 'user' | 'api-tokens' | 'theme' | 'sign-out' | 'chevron';

/** The accent colour used by the interface. */
export type AccentTheme =
	| 'default'
	| 'lime'
	| 'sushi'
	| 'lagoon'
	| 'waterfall'
	| 'grass'
	| 'purple'
	| 'lollipop'
	| 'flamingo'
	| 'orange'
	| 'yellow'
	| 'black';
