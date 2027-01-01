// All rights reserved.
// SPDX-License-Identifier: Apache-2.0

import { defineConfig } from 'vitest/config';

export default defineConfig({
	// The `@/` imports, as tsconfig.json maps them.
	resolve: { tsconfigPaths: true },
});
