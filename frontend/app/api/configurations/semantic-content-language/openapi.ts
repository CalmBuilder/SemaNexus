// SPDX-License-Identifier: Apache-2.0

import { z } from 'zod';
import { SEMANTIC_CONTENT_LANGUAGES } from '@/lib/semanticContentLanguage';
import type { OpenApiRoute } from '@/types/openapi';

export const semanticContentLanguageBody = z.object({
	language: z.enum(SEMANTIC_CONTENT_LANGUAGES),
});

export const openapi: OpenApiRoute = {
	get: {
		responses: {
			200: {
				description:
					'Language used by semantic compilation. Simplified Chinese by default.',
				schema: semanticContentLanguageBody,
			},
		},
	},
	put: {
		body: {
			description: 'Semantic content language for subsequent compilations.',
			schema: semanticContentLanguageBody,
		},
		responses: {
			200: { description: 'Saved language.', schema: semanticContentLanguageBody },
			400: { description: 'Invalid language or JSON.' },
		},
	},
};
